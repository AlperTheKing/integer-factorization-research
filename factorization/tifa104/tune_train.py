"""Run the two fixed upstream TIFA SIQS tuner searches, accounting for both budgets."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tuner", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    results = []
    for method in ("grid", "descent"):
        dest = args.out / method
        dest.mkdir()
        cmd = [str(args.tuner.resolve()), "--algo", "siqs", "--min", "72", "--max", "104",
               "--step", "4", "--trials", "25", "--seed", "111019", "--search", method,
               "--timeout", "0", "--out", str(dest.resolve())]
        start = time.monotonic()
        with (dest / "training.log").open("w") as log:
            try:
                p = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, timeout=90,
                                   env=dict(os.environ, OMP_NUM_THREADS="1"))
                status = "ok" if p.returncode == 0 else f"exit-{p.returncode}"
            except subprocess.TimeoutExpired:
                status = "90s-timeout"
        secs = time.monotonic() - start
        table = dest / "siqs.tuning"
        digest = hashlib.sha256(table.read_bytes()).hexdigest() if table.is_file() else "-"
        if status == "ok":
            rows = [s for s in table.read_text().splitlines() if s[:1].isdigit()]
            if [int(s.split()[0]) for s in rows] != list(range(72, 105, 4)):
                status = "incomplete"
        results.append((method, status, f"{secs:.4f}", digest))
        print(method, status, f"{secs:.2f}s", flush=True)
    with (args.out / "training.tsv").open("x") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["search", "status", "elapsed_s", "table_sha256"])
        w.writerows(results)


if __name__ == "__main__":
    main()
