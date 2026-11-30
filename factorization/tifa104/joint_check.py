"""Verify the packaged one-integer CLI with independent factor labels in prior panels."""
import argparse
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from fast_check import check


HERE = Path(__file__).resolve().parent
PANELS = (
    "../reference104/replication-inputs.tsv", "bench-holdout-inputs.tsv",
    "cold-inputs.tsv", "tail-holdout2-inputs.tsv", "valuation_fast-holdout-inputs.tsv",
    "tune-training-inputs.tsv", "tune-inputs.tsv", "ext-inputs.tsv",
    "reflect-holdout-inputs.tsv", "wide-inputs.tsv", "joint_holdout-inputs.tsv",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    cli = parser.parse_args().cli.resolve(strict=True)
    panels = {}
    seen = set()
    for name in PANELS:
        cases = []
        with (HERE / name).open() as src:
            for row in csv.DictReader(src, delimiter="\t"):
                n, p, q = (int(row[key], 16) for key in ("n_hex", "p_hex", "q_hex"))
                if p == q or p * q != n or n.bit_length() != int(row["bits"]) or n in seen:
                    raise ValueError(f"inconsistent or duplicated panel entry: {n}")
                seen.add(n)
                cases.append((n, [(p, 1), (q, 1)]))
        panels[name] = cases
    print("table\tpanel\tunique_inputs\tdefault_pass\tbalanced_pass", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["TIFA_TUNING_DIR"] = tmp
        for table in ("builtin", "official_grid"):
            if table == "official_grid":
                shutil.copyfile(HERE / "tune-grid.tuning", Path(tmp) / "siqs.tuning")
            for panel, cases in panels.items():
                for n, expected in cases:
                    for balanced in (False, True):
                        check(cli, hex(n), expected, balanced)
                print(table, panel, len(cases), len(cases), len(cases), sep="\t", flush=True)
        # Exercise documented primes, powers, products and input errors, with the
        # same packaged executable. Its earlier test also repeats the default panel.
        subprocess.run([sys.executable, "-B", str(HERE / "fast_check.py"), str(cli)],
                       check=True, stdout=sys.stderr)


if __name__ == "__main__":
    main()
