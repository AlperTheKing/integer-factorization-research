"""Choose disjoint labelled balanced 200-bit products before timing."""
import csv
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"measure"))
from panel import prime as draw_prime


def generate():
    excluded = set()
    with (HERE.parents[1]/"wide_residual/inputs.tsv").open() as f:
        for row in csv.DictReader(f,delimiter="\t"):
            excluded.update((int(row["p"]),int(row["q"])))
    for seed in (5010301,5010337):
        for group, count in (("balanced",6),("warm",1)):
            rng = random.Random(f"family-order-200/{seed}/{group}")
            idx = 0
            while idx<count:
                p,q = sorted((draw_prime(rng,100),draw_prime(rng,100)))
                if p==q or p in excluded or q in excluded or (p*q).bit_length()!=200:
                    continue
                excluded.update((p,q))
                yield (seed,group,idx,"200",f"{p*q:x}",f"{p:x}",f"{q:x}")
                idx += 1


if __name__ == "__main__":
    w=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    w.writerow("seed group index bits n_hex p_hex q_hex".split())
    w.writerows(generate())
