"""Freeze new, balanced 130-bit products before the transformed sieve is run."""
import csv
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
WIDTH = HERE.parents[1]/"width130"
sys.path.insert(0, str(WIDTH))
from fixtures import sample


def main():
    with (WIDTH/"join/inputs.tsv").open() as f:
        previous = list(csv.DictReader(f,delimiter="\t"))
    taken = {int(r[key]) for r in previous for key in ("p","q")}
    seen = {int(r["n"]) for r in previous}
    with (HERE.parents[1]/"measure/gate_inputs.tsv").open() as f:
        for r in csv.DictReader(f,delimiter="\t"):
            seen.add(int(r["n"]))
            taken.update((int(r["p"]),int(r["q"])))
    out = csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    out.writerow(("idx","split","width","replicate","n","p","q"))
    idx = 0
    for r in previous:
        if int(r["width"]) == 65:
            split = {"warm":"warm","train":"train","holdout":"previous"}[r["split"]]
            out.writerow((idx,split,65,r["replicate"],r["n"],r["p"],r["q"]))
            idx += 1
    assert idx == 31
    rng = random.Random(0x02F59D380)
    for rep in range(30):
        while True:
            n,p,q = sample(rng,65,seen)
            if p not in taken and q not in taken:
                break
        taken.update((p,q))
        out.writerow((idx,"fresh",65,rep,n,p,q))
        idx += 1


if __name__ == "__main__":
    main()
