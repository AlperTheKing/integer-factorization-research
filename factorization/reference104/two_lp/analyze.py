"""Paired comparison of the fixed two-LP policies with complete A4-verified timings."""
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from sieve_norm.analyze import METRICS, interval
from wider_sign.study import read, save


def main():
    calls = read(HERE/"calls.tsv.gz")
    grouped = defaultdict(list)
    strata = {}
    for r in calls:
        grouped[int(r["workers"]),r["arm"],r["n_hex"]].append(r)
        strata[r["n_hex"]] = (int(r["bits"]),r["seed"])
    if len(strata)!=48 or len(calls)!=2592 or any(
            len(v)!=3 or {z["repeat"] for z in v}!={"0","1","2"} for v in grouped.values()):
        raise ValueError("missing or repeated call")
    data = {k:{m:median(int(r[m]) for r in v) for m in METRICS} for k,v in grouped.items()}
    summaries, comparisons = [],[]
    for w in (1,2):
        arms = sorted({a for cap,a,n in data if cap==w})
        for bits in (0,144,168,192):
            inputs = sorted(n for n,(width,seed) in strata.items() if bits in (0,width))
            for arm in arms:
                result = dict(workers=w, bits=bits or "all", arm=arm, products=len(inputs))
                for m in METRICS:
                    result[m.replace("_ns","_ms")] = f"{mean(data[w,arm,n][m] for n in inputs)/1e6:.6f}"
                summaries.append(result)
            for ref,cand in (("one","two"),("one","coarse_one"),("two","rational"),
                             ("two","two_small"),("one","narrow"),("one","cap2"),
                             ("two","coarse_one"),("signed_tifa","one"),("upstream","one")):
                pairs = [(strata[n],data[w,ref,n]["wall_ns"],data[w,cand,n]["wall_ns"]) for n in inputs]
                ratio = sum(a for _,a,b in pairs)/sum(b for _,a,b in pairs)
                low,high = interval(pairs)
                comparisons.append(dict(workers=w,bits=bits or "all",reference=ref,candidate=cand,
                                        ref_over_candidate=f"{ratio:.5f}",ci_low=f"{low:.5f}",ci_high=f"{high:.5f}"))
    save(HERE/"summary.tsv",list(summaries[0]),summaries)
    save(HERE/"ratios.tsv",list(comparisons[0]),comparisons)
    for r in comparisons:
        if r["bits"]=="all": print(*r.values())


if __name__=="__main__":
    main()
