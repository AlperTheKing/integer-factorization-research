"""Reconstruct means and same-input speed ratios from every emitted, checked pair."""
import argparse
from collections import defaultdict
from pathlib import Path
import random
import statistics
from study import ARMS, read, write

MEDIAN = statistics.median


def intervals(times, groups, contrasts, seed, draws=2000):
    rows = []
    for scope, strata in groups.items():
        members = [n for group in strata for n in group]
        if not members:
            continue
        needed = sorted({arm for pair in contrasts for arm in pair})
        sums = {arm:sum(times[arm,n][0] for n in members) for arm in needed}
        bootstrap = {arm:[] for arm in needed}
        rng = random.Random(seed)
        for _ in range(draws):
            resampled = [n for group in strata for n in rng.choices(group, k=len(group))]
            for arm in needed:
                bootstrap[arm].append(sum(times[arm,n][0] for n in resampled))
        for candidate, ref in contrasts:
            ratios = sorted(b/a for a,b in zip(bootstrap[candidate],bootstrap[ref]))
            rows.append(dict(scope=scope,candidate=candidate,reference=ref,inputs=len(members),
                             ratio=f"{sums[ref]/sums[candidate]:.5f}",
                             lo95=f"{ratios[49]:.5f}",hi95=f"{ratios[1949]:.5f}"))
    return rows


def small(out):
    inputs = {r["n_hex"]:r for r in read(out/"inputs.tsv") if r["panel"]!="warm"}
    assert len(inputs)==384
    values = defaultdict(dict)
    for r in read(out/"calls.tsv.gz"):
        n = r["n_hex"]
        for k in ("p_hex","q_hex","panel","shape","bits"):
            assert inputs[n][k]==r[k]
        arm = r["engine"]+"."+r["proof"]
        reps = values[arm,n]
        rep = int(r["rep"])
        assert rep not in reps
        reps[rep] = (int(r["wall_ns"]), int(r["cpu_ns"]))
    assert len(values)==len(inputs)*len(ARMS)
    for reps in values.values():
        assert set(reps)==set(range(4))
    times = {k:tuple(map(MEDIAN,zip(*v.values()))) for k,v in values.items()}
    bins = defaultdict(lambda:defaultdict(list))
    for n,r in inputs.items():
        panel, bits, shape = [r[k] for k in ("panel","bits","shape")]
        for scope in ("all", panel, bits, shape, f"{bits}/{shape}"):
            bins[scope][panel,bits,shape].append(n)
    groups = {scope:list(by.values()) for scope,by in bins.items()}
    rows=[]
    for scope,strata in groups.items():
        ns=[n for group in strata for n in group]
        for eng,pro in ARMS:
            arm=eng+"."+pro
            wall,cpu=[statistics.mean(t)/1000 for t in zip(*(times[arm,n] for n in ns))]
            rows.append(dict(scope=scope,engine=eng,proof=pro,inputs=len(ns),
                             wall_us=f"{wall:.3f}",cpu_us=f"{cpu:.3f}"))
    write(out/"summary.tsv", rows[0].keys(), rows)
    contrasts = []
    for eng in ("replay","retained1","retained2","switch"):
        for candidate, refs in (("a4",("mr128","sqft128","a4_guard","flint","pari_guard")),
                                ("candidate",("flint","pari_guard","stock_guard")),
                                ("a4_exact",("candidate","pari_guard"))):
            contrasts.extend((eng+"."+candidate,eng+"."+ref) for ref in refs)
    for proof in ("a4","a4_guard","candidate","flint","pari_guard"):
        contrasts.append(("switch."+proof, "retained2."+proof))
    # Bootstrap representative engines and comparisons on the primary population
    # and by total width on which the published switch depends.
    select = {s:groups[s] for s in ("all","e","f","96","112","128")}
    rows=intervals(times,select,contrasts,735191)
    write(out/"ratios.tsv",rows[0].keys(),rows)


def wide(out, tag):
    raw=read(out/(tag+"-calls.tsv.gz"))
    vals=defaultdict(list)
    labels={}
    for r in raw:
        n=r["n_hex"]
        assert int(r["p_hex"],16)*int(r["q_hex"],16)==int(n,16)
        assert r["p_status"] in ("1","2") and r["q_status"] in ("1","2")
        vals[r["proof"],n].append((int(r["wall_ns"]),int(r["cpu_ns"])))
        labels[n]=r["bits"]
    reps=1 if tag=="wide-exact" else 3
    assert all(len(v)==reps for v in vals.values())
    times={k:tuple(map(MEDIAN,zip(*v))) for k,v in vals.items()}
    widths=sorted(set(labels.values()),key=int)
    groups={w:[[n for n in labels if labels[n]==w]] for w in widths}
    arms=sorted({arm for arm,n in vals})
    rows=[]
    for width, (ns,) in groups.items():
        for arm in arms:
            wall,cpu=[statistics.mean(t)/1e6 for t in zip(*(times[arm,n] for n in ns))]
            rows.append(dict(bits=width,proof=arm,inputs=len(ns),wall_ms=f"{wall:.5f}",cpu_ms=f"{cpu:.5f}"))
    write(out/(tag+"-summary.tsv"),rows[0].keys(),rows)
    if "a4" in arms:
        rows=intervals(times,groups,[("a4",x) for x in arms if x!="a4"],736289)
        write(out/(tag+"-ratios.tsv"),rows[0].keys(),rows)


def direct(out):
    from direct_study import ARMS as direct_arms
    cases={r["n_hex"]:r for r in read(out/"inputs.tsv") if r["panel"]!="warm"}
    arms=[a+"."+b for a,b in direct_arms]
    raw=defaultdict(dict)
    for r in read(out/"direct-calls.tsv.gz"):
        n=r["n_hex"]
        assert all(r[k]==cases[n][k] for k in ("bits","shape","panel","p_hex","q_hex"))
        reps=raw[r["engine"]+"."+r["proof"],n]
        index=int(r["rep"])
        assert index not in reps
        reps[index]=(int(r["wall_ns"]),int(r["cpu_ns"]))
    assert len(raw)==len(arms)*len(cases) and all(set(v)==set(range(4)) for v in raw.values())
    times={k:tuple(map(MEDIAN,zip(*v.values()))) for k,v in raw.items()}
    strata=defaultdict(lambda:defaultdict(list))
    for n,r in cases.items():
        for scope in ("all",r["bits"],r["shape"]):
            strata[scope][r["panel"],r["bits"],r["shape"]].append(n)
    groups={s:list(v.values()) for s,v in strata.items()}
    rows=[]
    for scope,structure in groups.items():
        ns=[n for g in structure for n in g]
        for arm in arms:
            wall,cpu=[statistics.mean(col)/1000 for col in zip(*(times[arm,n] for n in ns))]
            rows.append(dict(scope=scope,arm=arm,inputs=len(ns),wall_us=f"{wall:.3f}",cpu_us=f"{cpu:.3f}"))
    write(out/"direct-summary.tsv",rows[0].keys(),rows)
    rows=intervals(times,{"all":groups["all"]},[("retained1.pari_guard",ref) for ref in arms
                                                if ref!="retained1.pari_guard"],781309)
    write(out/"direct-ratios.tsv",rows[0].keys(),rows)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("tag", choices=("small","direct","wide-probable","wide-exact","reuse"))
    args=parser.parse_args()
    if args.tag=="small": small(args.out)
    elif args.tag=="direct": direct(args.out)
    else: wide(args.out,args.tag)
