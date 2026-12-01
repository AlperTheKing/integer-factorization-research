"""Draw independent, labelled arithmetic fixtures, excluding earlier panel primes."""
import csv
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VO = HERE.parents[1]
sys.path.insert(0, str(VO / "measure"))
from panel import prime

SEEDS = (6408701,6408739)
WIDTHS = (198,200,206)


def generate():
    factor = VO.parent
    files = [*sorted((factor / "reference104/family_yield").glob("*inputs.tsv")),
             *sorted((factor / "reference104/early_square").glob("*inputs.tsv")),
             VO / "family_order/bench/inputs.tsv", VO / "wide_residual/inputs.tsv",
             *(VO / "measure" / name for name in ("first.tsv","second.tsv","gate_inputs.tsv"))]
    old = set()
    for path in files:
        with path.open() as f:
            reader = csv.DictReader(f,delimiter="\t")
            for r in reader:
                if "p_hex" in r:
                    old.update(int(r[k],16) for k in ("p_hex","q_hex"))
                elif "p" in r and "q" in r:
                    old.update(int(r[k]) for k in ("p","q"))
    for seed in SEEDS:
        for bits in WIDTHS:
            for group,count in (("balanced",3),("warm",1)):
                rng = random.Random(f"family-size-transfer/{seed}/{bits}/{group}")
                for index in range(count):
                    while True:
                        p,q = sorted((prime(rng,bits//2),prime(rng,bits//2)))
                        if p != q and p not in old and q not in old and (p*q).bit_length() == bits:
                            break
                    old.update((p,q))
                    yield (seed,group,index,bits,f"{p*q:x}",f"{p:x}",f"{q:x}")


if __name__ == "__main__":
    w = csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    w.writerow(("seed","group","index","bits","n_hex","p_hex","q_hex"))
    w.writerows(generate())
