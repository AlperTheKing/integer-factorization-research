"""Grade the frozen orders against every productive dependency and resample by input."""
import csv
import itertools
import math
import sys
from collections import Counter
from pathlib import Path

from predict import HERE, orders_for_fixture, write_table

sys.path.insert(0,str(HERE.parent/"support"))
from supports import productive_polynomials


def endpoints():
    results = []
    for idx in range(8):
        words = list(productive_polynomials(idx))
        orders = orders_for_fixture(idx)
        for name, order in orders.items():
            position = {ordinal:i+1 for i,ordinal in enumerate(order)}
            count,pos,mask = min((*max((position[o],p) for o,p in last.items()),mask) for mask,last in words)
            assert count == len(order)
            if name == "stock":
                reference = (count,pos)
            else:
                assert reference == (count,pos)
            results.append({"idx":idx, "schedule":name, "first_polys":count,
                            "physical_pos":pos, "basis_mask":mask})
    write_table(HERE/"endpoints.tsv",results)


def input_bootstrap():
    with (HERE/"summary.tsv").open() as f:
        rows = [r for r in csv.DictReader(f,delimiter="\t") if r["idx"]!="all"]
    n = len(rows)
    assert n == 8
    score = {}
    for policy in ("pilot","first"):
        score[policy] = [sum(int(r[key]) for key in ("paid_pilots_score",policy+"_full",policy+"_match"))
                         for r in rows]
    weighted = []
    for ids in itertools.combinations_with_replacement(range(n),n):
        freq = math.factorial(n)//math.prod(math.factorial(k) for k in Counter(ids).values())
        ratio = sum(score["pilot"][i] for i in ids)/sum(score["first"][i] for i in ids)
        weighted.append((ratio,freq))
    count = sum(freq for _,freq in weighted)
    assert count == n**n
    cumulative = 0
    lo = hi = None
    for ratio,freq in sorted(weighted):
        cumulative += freq
        if lo is None and 40*cumulative >= count:
            lo = ratio
        if hi is None and 40*cumulative >= 39*count:
            hi = ratio
    print(f"Pilot/first score: {sum(score['pilot'])/sum(score['first']):.6f}; input bootstrap 95% interval [{lo:.6f}, {hi:.6f}]")


if __name__ == "__main__":
    endpoints()
    input_bootstrap()
