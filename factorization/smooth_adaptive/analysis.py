"""Stratified paired analysis of the frozen, independently checked calling protocol."""
from collections import Counter, defaultdict
import hashlib
import json
import math
import random
import statistics as st
import sys

from study import HERE, NAMES, canon, freeze, read_rows, save_rows

METRICS = ("wall_ns","extract_ns","a4_ns","fallback_ns","cpu_ns")


def summarize(panel):
    cases={r["id"]:r for r in read_rows(HERE/f"{panel}_inputs.tsv.gz")}
    blocks=read_rows(HERE/f"{panel}_blocks.tsv")
    rows=read_rows(HERE/f"{panel}_calls.tsv.gz")
    hashes={}
    for key,r in cases.items():
        factors=[part.split("^") for part in r["factors"].split(",")]
        assert math.prod(int(p,16)**int(e) for p,e in factors)==int(r["n_hex"],16)
        hashes[key]=hashlib.sha256(canon(r["factors"]).encode()).hexdigest()
    by=defaultdict(dict)
    statuses=Counter()
    for r in rows:
        i=r["id"]; arm=r["arm"]; w=int(r["workers"]); rep=int(r["rep"])
        assert r["role"]==cases[i]["role"] and r["output_sha256"]==hashes[i]
        assert int(r["wall_ns"])>=sum(int(r[m]) for m in ("extract_ns","a4_ns","fallback_ns"))
        assert rep not in by[w,arm,i]
        by[w,arm,i][rep]=r
        statuses[r["role"],"inputs"]+=1
        statuses[r["role"],"checks"]+=int(r["a4_calls"])
        statuses[r["role"],"composites"]+=int(r["composite_rejections"])
    assert all(set(v)==set(range(5)) for v in by.values()) and all(int(b["returned"])==len(cases) for b in blocks)
    ids=[k for k,r in cases.items() if r["role"]=="formal"]
    med={k:{m:st.median(int(r[m]) for r in v.values()) for m in METRICS} for k,v in by.items()}
    groups={"all":ids}
    for field in ("bits","family"):
        for name in sorted({cases[i][field] for i in ids}):
            groups[name]=[i for i in ids if cases[i][field]==name]
    summary=[]
    arms={w:sorted({a for ww,a,i in med if ww==w}) for w in (1,2)}
    for w in (1,2):
        for a in arms[w]:
            b=[r for r in blocks if int(r["workers"])==w and r["arm"]==a]
            assert len(b)==5
            for name,g in groups.items():
                result=dict(group=name,workers=w,arm=a,method=NAMES[a],inputs=len(g))
                for m in METRICS:
                    result[m.replace("_ns","_us")]=round(st.mean(med[w,a,i][m] for i in g)/1000,5)
                result.update(peak_MiB=round(max(int(z["peak_rss_bytes"]) for z in b)/2**20,4),
                    setup_us=round(st.median(int(z["setup_ns"]) for z in b)/1000,2))
                summary.append(result)
    save_rows(HERE/f"{panel}_summary.tsv",summary)
    print(panel,dict(statuses))
    if panel=="discovery":
        chosen={}; conf={}
        for w in (1,2):
            chosen[str(w)]={}
            for m in ("wall_ns","extract_ns"):
                for new in (False,True):
                    aa=[a for a in arms[w] if a.startswith("k")==new]
                    if m=="extract_ns":
                        aa=[a for a in aa if a!="f5"]
                    winner=min(aa,key=lambda a:(sum(med[w,a,i][m] for i in ids),a))
                    chosen[str(w)][m+("_rust" if new else "_ref")]=winner
            conf[str(w)]=sorted(set(chosen[str(w)].values())|{"k3","k4","r2","r3","f5"})
        freeze(HERE/"selection.json",dict(winners=chosen,confirmation=conf))
        return
    selection=json.loads((HERE/"selection.json").read_text())["winners"]
    ratios=[]
    for name,g in groups.items():
        strata=defaultdict(list)
        for index,i in enumerate(g):
            r=cases[i]; strata[r["seed"],r["family"],r["bits"]].append(index)
        assert {len(v) for v in strata.values()}=={4}
        rng=random.Random("adaptive-997-ci/"+name)
        draws=[[i for v in strata.values() for i in rng.choices(v,k=4)] for _ in range(5000)]
        for w in (1,2):
            selected=selection[str(w)]
            for m in ("wall_ns","extract_ns"):
                ref=selected[m+"_ref"]; rust=selected[m+"_rust"]
                contrasts=list(dict.fromkeys(((ref,rust),("k3","k4"),("r2",rust),("r3",rust))))
                if m=="wall_ns": contrasts.append(("f5",rust))
                for a,b in contrasts:
                    if a==b: continue
                    x=[med[w,a,i][m] for i in g]; y=[med[w,b,i][m] for i in g]
                    point=sum(x)/sum(y)
                    boot=sorted(sum(x[i] for i in ix)/sum(y[i] for i in ix) for ix in draws)
                    ratios.append(dict(group=name,workers=w,metric=m,reference=a,candidate=b,
                        inputs=len(g),ratio=round(point,6),lo=round(boot[124],6),hi=round(boot[4874],6),
                        candidate_wins=sum(l>r for l,r in zip(x,y))))
    save_rows(HERE/"confirmation_ratios.tsv",ratios)


if __name__=="__main__":
    summarize(sys.argv[1])
