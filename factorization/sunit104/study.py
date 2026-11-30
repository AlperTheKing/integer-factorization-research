"""Single-process scalar service comparison. Each failed candidate calls the expanded reference."""
import argparse
import csv
import gzip
import hashlib
import io
import itertools
import json
import os
import platform
import random
import statistics
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PANEL = HERE.parent / "tifa104/joint_holdout-inputs.tsv"
ARMS = ("baseline", "ordinary", "forced")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_rows(path, data):
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(data[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


def run(binary, arm, panel, work):
    input_path, output_path = work / "input", work / "output"
    input_path.write_text("".join(row["n_hex"] + "\n" for row in panel))
    with input_path.open("rb") as ins, output_path.open("wb") as outs:
        proc = subprocess.Popen([str(binary), arm], stdin=ins, stdout=outs)
        _, status, usage = os.wait4(proc.pid, 0)
        proc.returncode = os.waitstatus_to_exitcode(status)
        if proc.returncode:
            raise RuntimeError(f"{arm} exited with status {proc.returncode}")
    observations = list(csv.DictReader(io.StringIO(output_path.read_text()), delimiter="\t"))
    assert len(observations) == len(panel)
    for observed, certified in zip(observations, panel, strict=True):
        assert observed["n_hex"] == certified["n_hex"] and observed["bits"] == certified["bits"]
        assert sorted([int(observed[k], 16) for k in ("p_hex", "q_hex")]) == sorted(
            int(certified[k], 16) for k in ("p_hex", "q_hex"))
    # Darwin reports bytes, Linux KiB. This is per-child maximum resident size.
    return observations, usage.ru_maxrss if platform.system() == "Darwin" else usage.ru_maxrss * 1024


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    binary, out = args.binary.resolve(), args.out
    out.mkdir(parents=True, exist_ok=False)
    with PANEL.open() as source:
        panel = list(csv.DictReader(source, delimiter="\t"))
    schedules = list(itertools.permutations(ARMS))
    freeze = {"ordering": schedules, "machine": platform.machine(), "platform": platform.platform(),
              "binary_sha256": digest(binary), "panel_sha256": digest(PANEL),
              "sources": {p: digest(HERE / p) for p in ("protocol.md", "search.rs", "arithmetic.c",
                                                          "reference.c", "study.py", "build.sh")}}
    (out / "study-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n")
    all_rows, resources = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for repeat, order in enumerate(schedules):
            rng = random.Random(0x387742 + repeat)
            rows = []
            widths = sorted({int(r["bits"]) for r in panel}, reverse=bool(repeat % 2))
            for width in widths:
                block = [r for r in panel if int(r["bits"]) == width]
                rng.shuffle(block)
                rows.extend(block)
            for slot, arm in enumerate(order):
                results, peak = run(binary, arm, rows, Path(tmp))
                all_rows.extend({"repeat": repeat, "slot": slot, **r} for r in results)
                resources.append({"repeat": repeat, "slot": slot, "arm": arm, "rss_bytes": peak})
    write_rows(out / "study-cases.tsv", all_rows)
    source = out / "study-cases.tsv"
    (out / "study-cases.tsv.gz").write_bytes(gzip.compress(source.read_bytes(), mtime=0))
    source.unlink()
    write_rows(out / "study-memory.tsv", resources)
    summary = []
    for label, low, high in (("narrow", 72, 104), ("wide", 112, 128)):
        for arm in ARMS:
            group = [r for r in all_rows if r["arm"] == arm and low <= int(r["bits"]) <= high]
            per_input = {}
            for row in group:
                per_input.setdefault(row["n_hex"], []).append(row)
            metrics = {}
            for key in ("tried", "smooth", "rank", "dependencies", "native"):
                for values in per_input.values():
                    assert len({r[key] for r in values}) == 1
                metrics[key] = sum(int(values[0][key]) for values in per_input.values())
            total_ns = sum(int(r["service_ns"]) for r in group)
            setup_ns = sum(int(r["setup_ns"]) for r in group)
            search_ns = sum(int(r["search_ns"]) for r in group)
            # The arithmetic mean charges each width's preparations once per eight inputs.
            summary.append(dict(group=label, arm=arm, inputs=len(per_input), observations=len(group),
                                **metrics, mean_service_us=f"{total_ns / len(group) / 1000:.3f}",
                                mean_setup_us=f"{setup_ns / len(group) / 1000:.3f}",
                                mean_search_us=f"{search_ns / len(group) / 1000:.3f}",
                                within_input_median_us=f"{statistics.mean(statistics.median(int(r['service_ns']) for r in v) for v in per_input.values()) / 1000:.3f}"))
    write_rows(out / "study-summary.tsv", summary)
    print((out / "study-summary.tsv").read_text(), end="")


if __name__ == "__main__":
    main()
