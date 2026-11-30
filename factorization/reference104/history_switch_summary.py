"""Summarize paired resident calls by stream and whole-batch throughput."""
import argparse
from collections import defaultdict
import csv
import gzip
from pathlib import Path
import random
import statistics

from hybrid_range_study import table, write
from history_switch_study import ARMS, WIDTHS, SEEDS, REGIMES, STREAM_SIZE


def bounds(values):
    ordered = sorted(values)
    return ordered[100], ordered[3899]


def main(out):
    def name(s): return out / ("history_switch-" + s)
    labels = {r["n_hex"]:r for r in table(name("inputs.tsv"))}
    by_input = defaultdict(list)
    routes = {}
    with gzip.open(name("calls.tsv.gz"),"rt") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            n,arm = r["n_hex"],r["arm"]
            assert (r["p_hex"],r["q_hex"])==(labels[n]["p_hex"],labels[n]["q_hex"])
            assert int(r["p_hex"],16)*int(r["q_hex"],16)==int(n,16)
            assert r["fallback"]=="0" and int(r["wall_ns"])>0
            key = (n,arm)
            by_input[key].append(int(r["wall_ns"]))
            assert routes.setdefault(key,r["route"])==r["route"]
    costs = defaultdict(lambda:defaultdict(float))
    decisions = defaultdict(int)
    for (n,arm), ts in by_input.items():
        assert len(ts)==6
        r=labels[n]
        key = int(r["bits"]),r["regime"],int(r["seed"])
        costs[key][arm] += statistics.median(ts)/1000
        if arm=="hybrid" and routes[n,arm]=="sieve":
            decisions[key]+=1
    assert len(costs)==len(WIDTHS)*len(SEEDS)*len(REGIMES) and len(by_input)==3*len(labels)
    rows = []
    for width in [*WIDTHS,"all"]:
        for label, regimes in [("stable",["balanced","mixed"]), *((g,[g]) for g in REGIMES)]:
            cells = [[(w,g,s) for s in SEEDS] for w in WIDTHS if width in (w,"all") for g in regimes]
            keys = sum(cells,[])
            count = len(keys)*STREAM_SIZE
            for ref in ("general","sieve"):
                def ratio(ks):
                    return sum(costs[k][ref] for k in ks)/sum(costs[k]["hybrid"] for k in ks)
                rng = random.Random(510137)
                lo,hi = bounds([ratio([k for c in cells for k in rng.choices(c,k=len(c))]) for _ in range(4000)])
                rows.append(dict(bits=width,regimes=label,streams=len(keys),n=count,ref=ref,
                                 ref_us=round(sum(costs[k][ref] for k in keys)/count,4),
                                 hybrid_us=round(sum(costs[k]["hybrid"] for k in keys)/count,4),
                                 ratio=round(ratio(keys),6),low95=round(lo,6),high95=round(hi,6),
                                 sieve_choices=sum(decisions[k] for k in keys)))
    write(name("summary.tsv"),rows)
    if not name("batch.tsv").exists():
        return
    raw = {(int(r["rep"]),int(r["workers"]),r["arm"]):int(r["batch_ns"]) for r in table(name("batch.tsv"))}
    assert len(raw)==32
    batches = []
    for workers in (1,6):
        for ref,cur in (((workers,"general"),(workers,"hybrid")), ((1,"hybrid"),(workers,"hybrid"))):
            if ref==cur:
                continue
            def times(ids,mode):return statistics.median(raw[i,*mode] for i in ids)/1e9
            ids = list(range(8))
            count = len(WIDTHS)*len(SEEDS)*2*STREAM_SIZE
            g,h=times(ids,ref),times(ids,cur)
            rng=random.Random(540179)
            boot = []
            for _ in range(4000):
                sample=rng.choices(ids,k=8)
                boot.append(times(sample,ref)/times(sample,cur))
            lo,hi = bounds(boot)
            batches.append(dict(workers=workers,reference=ref[1],ref_workers=ref[0],n=count,
                                ref_rate=round(count/g,3),hybrid_rate=round(count/h,3),
                                ratio=round(g/h,6),low95=round(lo,6),high95=round(hi,6)))
    write(name("batch-summary.tsv"),batches)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("results",type=Path)
    main(p.parse_args().results)
