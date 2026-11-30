"""Report paired all-population and large-residual costs for each equal-guard alternative."""
import argparse
from collections import defaultdict
from pathlib import Path
import statistics
from analyze import intervals
from guarded_study import ENGINES, PROOFS
from study import read, write


def summarize(a):
    cases={r["n_hex"]:r for f in (a.out/"inputs.tsv",a.previous)
           for r in read(f) if r["panel"]!="warm"}
    assert len(cases)==672
    data=defaultdict(dict)
    for r in read(a.out/"guarded-calls.tsv.gz"):
        n=r["n_hex"]
        assert all(r[k]==cases[n][k] for k in ("panel","bits","shape","p_hex","q_hex"))
        reps=data[r["engine"]+"."+r["proof"],n]
        i=int(r["rep"])
        assert i not in reps
        reps[i]=int(r["wall_ns"]),int(r["cpu_ns"])
    assert len(data)==len(ENGINES)*len(PROOFS)*len(cases) and all(set(v)==set(range(4)) for v in data.values())
    times={k:tuple(map(statistics.median,zip(*v.values()))) for k,v in data.items()}
    split=defaultdict(lambda:defaultdict(list))
    for n,r in cases.items():
        cohort="fresh384" if r["panel"] in ("e","f") else "previous288"
        regime="needs wide check" if int(r["q_hex"],16)>=3317044064679887385961981 else "conclusive small"
        for scope in ("all",cohort,r["bits"],regime):
            split[scope][r["panel"],r["shape"],r["bits"]].append(n)
    groups={s:list(v.values()) for s,v in split.items()}
    rows=[]
    for s,by in groups.items():
        ns=[n for group in by for n in group]
        for engine in ENGINES:
            for proof in PROOFS:
                wall,cpu=[statistics.mean(v)/1000 for v in zip(*(times[engine+"."+proof,n] for n in ns))]
                rows.append(dict(scope=s,engine=engine,proof=proof,inputs=len(ns),
                                 wall_us=f"{wall:.4f}",cpu_us=f"{cpu:.4f}"))
    write(a.out/"guarded-summary.tsv",rows[0].keys(),rows)
    comparisons=[(e+".a4_guard",e+"."+p) for e in ("replay","retained1","switch")
                 for p in PROOFS if p!="a4_guard"]
    primary={s:groups[s] for s in ("fresh384","previous288","needs wide check")}
    ratios=intervals(times,primary,comparisons,740089)
    write(a.out/"guarded-ratios.tsv",ratios[0].keys(),ratios)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out",type=Path)
    ap.add_argument("previous",type=Path)
    summarize(ap.parse_args())
