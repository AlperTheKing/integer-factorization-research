"""Compare full dependency supports from two independent scalar builds before timing."""
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
MOUNTS = Path("/private/tmp/qs-early-square")
RUN = Path("/private/tmp/qs-early-square-runner/runner")
A4 = Path("/private/tmp/pairproof-a4-01/liba4pair.dylib")


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def solve(mount, row):
    env = dict(os.environ, PAIRPROOF_REFERENCES=str(MOUNTS / mount), A4PAIR_LIB=str(A4),
               OMP_NUM_THREADS="1")
    result = subprocess.run([RUN, "retained1"], input=row["n_hex"] + "\n", text=True,
                            env=env, capture_output=True, timeout=90, check=True)
    mode, n, p, q, _, _, pv, qv, _, a4_ns = result.stdout.split()
    assert (mode, n, p, q) == ("retained1", row["n_hex"], row["p_hex"], row["q_hex"])
    assert int(p, 16) * int(q, 16) == int(n, 16) and pv == qv == "2" and int(a4_ns) > 0
    supports = []
    for line in result.stderr.splitlines():
        if line.startswith("SUPPORT "):
            _, size, *ids = line.split()
            assert len(ids) == int(size) == len(set(ids))
            supports.append(list(map(int, ids)))
    assert supports
    return supports


def main():
    previous = read(HERE.parent / "two_lp/interval_inputs.tsv")
    cases = [next(r for r in previous if int(r["bits"]) == b and r["group"] == "warm")
             for b in (144,168,192)] + read(HERE / "native-fixtures.tsv")
    checks = {}
    for row in cases:
        eager = solve("eager-trace", row)
        assert eager == solve("deferred-trace", row)
        checks[row["n_hex"]] = eager
        print(row["bits"], len(eager), "identical ordered dependency supports", flush=True)
    with (HERE / "deferred_supports.json.gz").open("wb") as file:
        with gzip.GzipFile(fileobj=file, mode="wb", mtime=0) as z:
            z.write(json.dumps(checks, separators=(",", ":")).encode())
    pin = {"cases":len(checks), "dependencies":sum(map(len, checks.values())),
           "original_row_occurrences":sum(len(s) for v in checks.values() for s in v),
           "successful_A4_checks":4 * len(cases), "sha256":{}}
    for path in (Path(__file__), HERE / "deferred_supports.json.gz", RUN, A4,
                 MOUNTS / "eager-trace/retained.dylib", MOUNTS / "deferred-trace/retained.dylib",
                 MOUNTS / "deferred-trace/libdeferred.dylib"):
        pin["sha256"][str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    (HERE / "deferred_check.json").write_text(json.dumps(pin, indent=2) + "\n")


if __name__ == "__main__":
    main()
