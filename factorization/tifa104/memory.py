"""Measure complete process high-water RSS on the second frozen TIFA panel."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile

from bench import FIELDS

HERE = Path(__file__).resolve().parent


def run(binary, payload, panel):
    with tempfile.TemporaryFile() as source, tempfile.TemporaryFile() as output:
        source.write(payload)
        source.seek(0)
        actions = [(os.POSIX_SPAWN_DUP2, source.fileno(), 0),
                   (os.POSIX_SPAWN_DUP2, output.fileno(), 1)]
        pid = os.posix_spawn(str(binary), [str(binary)], dict(os.environ, OMP_NUM_THREADS="1"),
                             file_actions=actions)
        _, status, usage = os.wait4(pid, 0)
        if os.waitstatus_to_exitcode(status) != 0:
            raise RuntimeError("service failed")
        output.seek(0)
        result = csv.DictReader(io.StringIO(output.read().decode()), delimiter="\t")
        for got, expected in zip(result, panel, strict=True):
            assert all(got[k] == expected[k] for k in FIELDS) and got["fallback"] == "0"
    return usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = ("stock_default", "merged_default", "stock_balanced", "merged_balanced")
    for arm in modes:
        p.add_argument(arm, type=Path)
    args = p.parse_args()
    if sys.platform != "darwin" and not sys.platform.startswith("linux"):
        p.error("requires wait4 on macOS or Linux")
    frozen = json.loads((HERE/"tail-holdout2-freeze.json").read_text())["sha256"]
    binaries = {arm: getattr(args, arm).resolve() for arm in modes}
    for arm, binary in binaries.items():
        assert hashlib.sha256(binary.read_bytes()).hexdigest() == frozen[arm]
    data = (HERE/"tail-holdout2-inputs.tsv").read_bytes()
    panel = list(csv.DictReader(io.StringIO(data.decode()), delimiter="\t"))
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(("round", "engine", "verified", "peak_rss_bytes"))
    for rep in range(4):
        for arm in modes[rep:]+modes[:rep]:
            writer.writerow((rep, arm, len(panel), run(binaries[arm], data, panel)))


if __name__=="__main__":
    main()
