"""Draw the two independent multiprime fixture groups and prove each label."""
import csv
from math import prod
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "measure"))
from panel import prime


def main():
    with (HERE.parent / "inputs.tsv").open() as f:
        used = {int(r[key]) for r in csv.DictReader(f,delimiter="\t")
                for key in ("p0","p1","p2","p3") if r[key]}
    out = csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    out.writerow(("idx","panel","k","n","p0","p1","p2","p3"))
    index = 0
    for panel,seed in (("a",0xF13A9027),("b",0x67CD52A1)):
        rng = random.Random(seed)
        for widths in ((65,65),(43,43,44),(32,32,33,33)):
            count = 0
            while count < 4:
                factors = sorted(prime(rng,w) for w in widths)
                n = prod(factors)
                if n.bit_length()!=130 or len(set(factors))!=len(factors) or used.intersection(factors):
                    continue
                used.update(factors)
                out.writerow((index,panel,len(factors),n,*factors,*([""]*(4-len(factors)))))
                index += 1
                count += 1


if __name__ == "__main__":
    main()
