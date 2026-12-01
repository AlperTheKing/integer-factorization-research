"""Freeze a labelled scalar benchmark with disjoint confirmation primes."""
import csv
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from fixtures import sample

WIDTHS = (18, 28, 38, 48, 58, 65)


def rows(path):
    with path.open() as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def main():
    development = rows(HERE.parent / "inputs.tsv")
    prior = development + rows(HERE.parent / "deadline/inputs.tsv")
    used_primes = {int(r[k]) for r in prior for k in ("p", "q")}
    seen = {int(r["n"]) for r in prior}
    rng = random.Random(0x130AC70B)
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(("idx", "split", "width", "replicate", "n", "p", "q"))
    first = development[0]
    assert first["panel"] == "warm" and len(development) == 61
    out.writerow((0, "warm", first["width"], 0, first["n"], first["p"], first["q"]))
    idx = 0
    for width in WIDTHS:
        group = [r for r in development[1:] if int(r["width"]) == width]
        assert len(group) == 10
        for rep, r in enumerate(group):
            idx += 1
            out.writerow((idx, "train", width, rep, r["n"], r["p"], r["q"]))
    for width in WIDTHS:
        for rep in range(20):
            while True:
                n, p, q = sample(rng, width, seen)
                if p not in used_primes and q not in used_primes:
                    break
            used_primes.update((p, q))
            idx += 1
            out.writerow((idx, "holdout", width, rep, n, p, q))


if __name__ == "__main__":
    main()
