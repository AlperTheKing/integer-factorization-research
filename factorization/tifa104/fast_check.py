"""Validate the normal API example with unlabeled inputs and independently held answers."""
import argparse
import csv
import math
from pathlib import Path
import subprocess


def check(cli, argument, expected, balanced=False):
    command = [str(cli)] + (["--balanced"] if balanced else []) + [argument]
    result = subprocess.run(command, check=True, text=True, capture_output=True, timeout=120)
    values = [tuple(map(int, line.split("\t"))) for line in result.stdout.splitlines()]
    if sorted(values) != sorted(expected) or result.stderr:
        raise ValueError((argument, expected, result.stdout, result.stderr))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    cli = parser.parse_args().cli.resolve()
    panel = Path(__file__).resolve().parents[1] / "reference104/replication-inputs.tsv"
    with panel.open() as f:
        cases = list(csv.DictReader(f, delimiter="\t"))
    for case in cases:
        expected = [(int(case[k], 16), 1) for k in ("p_hex", "q_hex")]
        check(cli, "0x" + case["n_hex"], expected)
    # The three large primes are the classical Mersenne primes M31, M61 and M89.
    m31, m61, m89 = (2**k - 1 for k in (31, 61, 89))
    extra = [[(2, 1)], [(17, 1)], [(2, 9), (3, 4), (11, 2)], [(101, 7)],
             [(3, 2), (13, 1), (m31, 1)], [(m31, 1), (m89, 1)], [(m61, 1), (m89, 1)]]
    for expected in extra:
        n = math.prod(p**e for p, e in expected)
        for balanced in (False, True):
            check(cli, str(n), expected, balanced)
    for invalid in ["0", "1", "-100", "z", "0x"]:
        if subprocess.run([str(cli), invalid], capture_output=True).returncode != 2:
            raise ValueError(f"unexpected acceptance of invalid input {invalid}")
    print(f"{len(cases)} default panel factorizations, {2 * len(extra)} public-API controls,"
          " 5 input errors verified")


if __name__ == "__main__":
    main()
