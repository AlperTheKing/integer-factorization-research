"""Generate the predeclared integer fixtures using FLINT-proven factor labels."""
import csv
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "measure"))
from panel import prime


def sample(rng, width, seen):
    while True:
        p, q = sorted((prime(rng, width), prime(rng, 130 - width)))
        n = p * q
        if n.bit_length() == 130 and n not in seen and p != q:
            seen.add(n)
            return n, p, q


def main():
    seen = set()
    with (HERE / "inputs.tsv").open("w", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("panel", "width", "idx", "n", "p", "q"))
        writer.writerow(("warm", 65, 0, *sample(random.Random(0x15305C28), 65, seen)))
        for name, seed in (("a", 0x40218A63), ("b", 0x71534C2D)):
            rng = random.Random(seed)
            for width in (18, 28, 38, 48, 58, 65):
                for idx in range(5):
                    writer.writerow((name, width, idx, *sample(rng, width, seen)))


if __name__ == "__main__":
    main()
