"""Analyze measured calls and distinguish identical plans from empirical wins."""
import argparse
from collections import defaultdict
from pathlib import Path
import random
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "cofactor_strategy"))
from study_analyze import percentile
from study_setup import read, write


def main(out):
    records = read(out/"blind.tsv.gz")
    labels = {r["n_hex"]:r for r in read(out/"inputs.tsv")}
    measured = defaultdict(list)
    for r in records:
        n = r["n_hex"]
        assert (r["p_hex"],r["q_hex"]) == (labels[n]["p_hex"],labels[n]["q_hex"])
        assert int(r["p_hex"],16)*int(r["q_hex"],16) == int(n,16)
        measured[r["stage"],n].append(r)
    methods = sorted({m for m,_ in measured})
    assert len(labels)==432 and len(measured)==len(labels)*len(methods)
    ns, cpu, hits = {}, {}, {}
    for key, repeats in measured.items():
        assert sorted(int(r["rep"]) for r in repeats)==[0,1,2,3]
        ns[key]=statistics.median(int(r["wall_ns"]) for r in repeats)
        cpu[key]=statistics.median(int(r["cpu_ns"]) for r in repeats)
        flag={r["hit"] for r in repeats}
        assert len(flag)==1
        hits[key]=int(flag.pop())
    groups = {"all":sorted(labels)}
    for field in ("panel","bits","shape"):
        for name in sorted({r[field] for r in labels.values()}):
            groups[name] = sorted(n for n,r in labels.items() if r[field]==name)
    for bits in ("96","112","128"):
        for shape in sorted({r["shape"] for r in labels.values()}):
            groups[f"{bits}/{shape}"]=[n for n in groups[bits] if labels[n]["shape"]==shape]
    contrasts = [("expanded",m) for m in methods if m!="expanded"]
    contrasts += [("negjac","negplain"),("negjac","negfixed"),("negwheel","negfixedwheel"),
                  ("negwheel","negjac"),("smalledw","smalltecm")]
    summary,ratios=[],[]
    for group,items in groups.items():
        for m in methods:
            summary.append(dict(group=group,method=m,inputs=len(items),
                  mean_wall_us=f"{statistics.mean(ns[m,n] for n in items)/1000:.3f}",
                  mean_cpu_us=f"{statistics.mean(cpu[m,n] for n in items)/1000:.3f}",
                  prefix_hits=sum(hits[m,n] for n in items)))
        if "/" in group:
            continue
        strata=defaultdict(list)
        for i,n in enumerate(items):
            r=labels[n]
            strata[r["panel"],r["bits"],r["shape"]].append(i)
        x={m:[ns[m,n] for n in items] for m in methods}
        sums={m:sum(a) for m,a in x.items()}
        draws=defaultdict(list)
        rng=random.Random("geometry-ci-v1/"+group)
        for _ in range(2000):
            sample=[i for ids in strata.values() for i in rng.choices(ids,k=len(ids))]
            totals={m:sum(a[i] for i in sample) for m,a in x.items()}
            for a,b in contrasts:
                draws[a,b].append(totals[b]/totals[a])
        for (a,b),values in draws.items():
            values.sort()
            ratios.append(dict(group=group,candidate=a,reference=b,ratio=f"{sums[b]/sums[a]:.5f}",
                          lo95=f"{percentile(values,.025):.5f}",hi95=f"{percentile(values,.975):.5f}"))
    write(out/"summary.tsv",summary)
    write(out/"ratios.tsv",ratios)
    blocks=defaultdict(list)
    for r in read(out/"blind-blocks.tsv"):
        blocks[r["stage"]].append(r)
    memory=[]
    for stage, rows in sorted(blocks.items()):
        mem=[int(r["rss_bytes"])/2**20 for r in rows]
        busy=[float(r["host_busy_percent"]) for r in rows if r["host_busy_percent"]]
        memory.append(dict(method=stage,blocks=len(rows),median_peak_mib=f"{statistics.median(mem):.3f}",
                   max_peak_mib=f"{max(mem):.3f}",observed_host_intervals=len(busy),
                   median_host_busy_percent=f"{statistics.median(busy):.2f}" if busy else ""))
    write(out/"memory.tsv",memory)
    mechanisms=[]
    for group,items in groups.items():
        for baseline,variant in (("negplain","negjac"),("negfixed","negjac"),
                                 ("negfixedwheel","negwheel"),("negjac","negwheel"),
                                 ("smalltecm","smalledw")):
            flags=[(hits[baseline,n],hits[variant,n]) for n in items]
            mechanisms.append(dict(group=group,baseline=baseline,variant=variant,inputs=len(items),
                both=flags.count((1,1)),baseline_only=flags.count((1,0)),
                variant_only=flags.count((0,1)),neither=flags.count((0,0))))
    write(out/"mechanisms.tsv",mechanisms)
    print("Products and repeated pairs verified:",len(records))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out",type=Path)
    main(ap.parse_args().out)
