"""Paired estimates for the fixed input mixture and declared benchmark arms."""

import itertools
import random
import statistics
from collections import defaultdict

from study_setup import ARMS, HERE, SHAPES, WIDTHS, read, write

SINGLE = ("stock1","retained1","sieve","cado","cross12","twin","cado_plan","cross_plan","full_plan",
          "msiqs1","flint1","parifactor1")
TWO = ("stock2","retained2","sieve2","switch","race","full_race")
CONTRASTS = [("full_plan", ref) for ref in SINGLE if ref!="full_plan"]
CONTRASTS += [("full_race", ref) for ref in (*TWO, "full_plan") if ref!="full_race"]
CONTRASTS += [("cross12","twin"),("cado_plan","retained1"),("cross_plan","retained1"),("cado_plan","sieve")]


def percentile(ordered, probability):
    point = (len(ordered)-1) * probability
    i = int(point)
    return ordered[i] + (ordered[min(i+1,len(ordered)-1)]-ordered[i]) * (point-i)


def run():
    raw = read(HERE/"study-blind-calls.tsv.gz")
    labels, batches = {}, defaultdict(list)
    for row in raw:
        n = row["n_hex"]
        labels[n] = (row["panel"],int(row["bits"]),row["shape"])
        batches[n,row["stage"]].append(row)
    assert set(SINGLE+TWO) == set(ARMS)
    assert len(labels)==192 and len(raw)==len(labels)*len(ARMS)*4
    wall, cpu, hits = {}, {}, {}
    for key, rows in batches.items():
        assert len(rows)==4 and {r["rep"] for r in rows}==set("0123")
        wall[key] = statistics.median(int(r["wall_ns"]) for r in rows)
        cpu[key] = statistics.median(int(r["cpu_ns"]) for r in rows)
        hits[key] = sum(int(r["hit"]) for r in rows)

    groups = {"all": sorted(labels)}
    for panel in ("g","h"):
        groups[panel] = sorted(n for n,(p,_,_) in labels.items() if p==panel)
    for w in WIDTHS:
        groups[str(w)] = sorted(n for n,(_,bits,_) in labels.items() if bits==w)
        for shape in SHAPES:
            groups[f"{w}/{shape}"] = [n for n in groups[str(w)] if labels[n][2]==shape]
    for shape in SHAPES:
        groups[shape] = sorted(n for n,(_,_,s) in labels.items() if s==shape)
    summary, ratios = [], []
    for name, numbers in groups.items():
        total = {}
        for arm in ARMS:
            total[arm] = sum(wall[n,arm] for n in numbers)
            wall_us = total[arm] / len(numbers)/1000
            cpu_us = sum(cpu[n,arm] for n in numbers)/len(numbers)/1000
            summary.append(dict(group=name,arm=arm,worker_cap=1 if arm in SINGLE else 2,inputs=len(numbers),
                                mean_median_wall_us=f"{wall_us:.3f}",mean_median_cpu_us=f"{cpu_us:.3f}",
                                prefix_hits=sum(hits[n,arm] for n in numbers),calls=4*len(numbers)))
        # Detailed width/shape cells have 8 inputs per seed. Retain point estimates there.
        if "/" in name:
            continue
        strata = defaultdict(list)
        for i, n in enumerate(numbers):
            strata[labels[n]].append(i)
        rng = random.Random(f"cofactor-bootstrap:{name}:601299")
        arm_sums = {arm: [] for arm in ARMS}
        costs = {arm: [wall[n,arm] for n in numbers] for arm in ARMS}
        for _ in range(2000):
            picked = list(itertools.chain.from_iterable(rng.choices(s,k=len(s)) for s in strata.values()))
            for arm, times in costs.items():
                arm_sums[arm].append(sum(times[i] for i in picked))
        for candidate, ref in CONTRASTS:
            ordered = sorted(b/a for a,b in zip(arm_sums[candidate],arm_sums[ref]))
            ratios.append(dict(group=name,candidate=candidate,reference=ref,inputs=len(numbers),
                               reference_over_candidate=f"{total[ref]/total[candidate]:.5f}",
                               lo_95=f"{percentile(ordered,0.025):.5f}",hi_95=f"{percentile(ordered,0.975):.5f}"))
    write(HERE/"study-summary.tsv",summary)
    write(HERE/"study-ratios.tsv",ratios)
    for r in ratios:
        if r["group"]=="all" and (r["candidate"],r["reference"]) in (
            ("full_plan","cado_plan"),("full_plan","retained1"),("full_race","retained2"),("cross12","twin")):
            print(r)


if __name__ == "__main__":
    run()
