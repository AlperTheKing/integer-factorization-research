"""Paired wall ratios for the separately frozen retained-fallback study."""

import random
import statistics
from collections import defaultdict
from study_setup import HERE, SHAPES, WIDTHS, read, write
from study_analyze import percentile
from follow_study import ARMS


def analyze():
    raw = read(HERE/"follow-blind-calls.tsv.gz")
    samples = defaultdict(list)
    labels = {}
    for r in raw:
        n = r["n_hex"]
        labels[n] = (r["panel"],int(r["bits"]),r["shape"])
        samples[n,r["stage"]].append(r)
    assert len(labels)==192 and len(raw)==192*len(ARMS)*4
    wall, cpu, hits = {}, {}, {}
    for key, rows in samples.items():
        assert len(rows)==4 and {r["rep"] for r in rows}==set("0123")
        wall[key] = statistics.median(int(r["wall_ns"]) for r in rows)
        cpu[key] = statistics.median(int(r["cpu_ns"]) for r in rows)
        hits[key] = sum(int(r["hit"]) for r in rows)
    groups = {"all":sorted(labels)}
    for panel in ("i","j"):
        groups[panel]=[n for n in groups["all"] if labels[n][0]==panel]
    for width in WIDTHS:
        groups[str(width)]=[n for n in groups["all"] if labels[n][1]==width]
    for shape in SHAPES:
        groups[shape]=[n for n in groups["all"] if labels[n][2]==shape]
    summary,ratios=[],[]
    for group,items in groups.items():
        totals = {k:sum(wall[n,k] for n in items) for k in ARMS}
        for name in ARMS:
            summary.append(dict(group=group,arm=name,inputs=len(items),calls=4*len(items),
                       prefix_hits=sum(hits[n,name] for n in items),
                       mean_median_wall_us=f"{totals[name]/len(items)/1000:.3f}",
                       mean_median_cpu_us=f"{sum(cpu[n,name] for n in items)/len(items)/1000:.3f}"))
        strata = defaultdict(list)
        for i,n in enumerate(items):
            strata[labels[n]].append(i)
        rng=random.Random(f"general-followup:951537:{group}")
        arrays={k:[wall[n,k] for n in items] for k in ARMS}
        draws=defaultdict(list)
        for _ in range(2000):
            pick=[i for s in strata.values() for i in rng.choices(s,k=len(s))]
            summed={k:sum(arr[i] for i in pick) for k,arr in arrays.items()}
            for reference in ARMS:
                if reference!="full_general":
                    draws[reference].append(summed[reference]/summed["full_general"])
        for reference,values in draws.items():
            values.sort()
            ratios.append(dict(group=group,candidate="full_general",reference=reference,inputs=len(items),
                        reference_over_candidate=f"{totals[reference]/totals['full_general']:.5f}",
                        lo_95=f"{percentile(values,.025):.5f}",hi_95=f"{percentile(values,.975):.5f}"))
    write(HERE/"follow-summary.tsv",summary)
    write(HERE/"follow-ratios.tsv",ratios)
    print(next(r for r in ratios if r["group"]=="all" and r["reference"]=="retained1"))


if __name__=="__main__":
    analyze()
