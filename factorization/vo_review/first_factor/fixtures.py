"""Matched 130-bit products sharing the identical smallest prime inside each block."""
import csv
from math import prod
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "measure"))
from panel import prime


def main():
    quartets = []
    used = set()
    for src in ("inputs.tsv", "confirm/inputs.tsv"):
        with (HERE.parent / "multi_leaf" / src).open() as f:
            for r in csv.DictReader(f, delimiter="\t"):
                ps = tuple(int(r[f"p{j}"]) for j in range(int(r["k"])))
                used.update(ps)
                if len(ps) == 4:
                    quartets.append(ps)
    if len(quartets) != 20 or len({p for ps in quartets for p in ps}) != 80:
        raise ValueError("unexpected parent fixtures")
    rng = random.Random(0x70B15E9D)
    w = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    w.writerow(("idx", "block", "shape", "n", "p0", "p1", "p2", "p3"))
    for block, ps in enumerate(quartets):
        for column, shape in enumerate((1, 2, 4)):
            if shape == 4:
                factors = ps
            else:
                bits = 98 if shape == 1 else 66
                while True:
                    large = prime(rng, bits)
                    factors = (*ps[:shape], large)
                    if prod(factors).bit_length() == 130 and large not in used:
                        used.add(large)
                        break
            w.writerow((3*block+column, block, shape, prod(factors),
                        *factors, *([""]*(4-len(factors)))))


if __name__ == "__main__":
    main()
