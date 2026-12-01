"""Draw the fixed 130-bit multi-prime fixtures, proving each label with FLINT."""
import csv
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "measure"))
from panel import prime


def main():
    used = set()
    w = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    w.writerow(("idx", "panel", "k", "n", "p0", "p1", "p2", "p3"))
    idx = 0
    for panel, seed in (("a", 0x1D705439), ("b", 0x7A284B93)):
        rng = random.Random(seed)
        for widths in ((43,43,44), (32,32,33,33)):
            count = 0
            while count < 6:
                factors = sorted(prime(rng, width) for width in widths)
                n = 1
                for p in factors:
                    n *= p
                if n.bit_length() != 130 or len(set(factors)) != len(widths) or used.intersection(factors):
                    continue
                used.update(factors)
                w.writerow((idx,panel,len(factors),n,*factors,*([""]*(4-len(factors)))))
                idx += 1
                count += 1


if __name__ == "__main__":
    main()
