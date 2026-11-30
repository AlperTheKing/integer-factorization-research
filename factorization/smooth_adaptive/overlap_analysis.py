"""Paired complete timings, verifier assignment and individual factorization validation."""
from collections import Counter,defaultdict
import json
import math
import random
from statistics import median,mean
from study import HERE,read_rows,save_rows,sha
from overlap_bench import METHODS,METRICS,roster

def brief(k):return "/".join(map(str,k))
def contrasts(winners):
    pairs=[]
    for ref in ((2,"routed","serial"),(2,"routed","guard40"),tuple(winners["1"]),tuple(winners["2"])):
        pairs.append((ref,(2,"routed","overlap24")))
    for m in METHODS:
        for ref in ((2,m,"serial"),(2,m,"guard40"),(1,m,"serial")):
            pairs.append((ref,(2,m,"overlap24")))
    for policy in ("serial","guard40","overlap24"):
        for ref in ("carry","FLINT"):pairs.append(((2,ref,policy),(2,"routed",policy)))
    return list(dict.fromkeys(pairs))

def main():
    cfg=json.loads((HERE/"overlap_pins.json").read_text());cases={r["id"]:r for r in read_rows(HERE/"overlap_inputs.tsv.gz")}
    raw=read_rows(HERE/"overlap_calls.tsv.gz");blocks=read_rows(HERE/"overlap_blocks.tsv");log=read_rows(HERE/"overlap_ledger.tsv.gz")
    med=defaultdict(dict); groups=defaultdict(list); verdicts=Counter();hashes={}
    for i,r in cases.items():
        t=r["factors"].split(","); assert math.prod(int(s.split("^")[0],16)**int(s.split("^")[1]) for s in t)==int(r["n_hex"],16)
        if r["role"]=="formal":
            for k in ("all",r["bits"],r["family"]):groups[k].append(i)
        hashes[i]=sha(r["factors"].encode())
    for r in raw:
        i=r["id"];k=(int(r["workers"]),r["method"],r["policy"]);j=int(r["rep"]);f=cases[i]
        assert k in roster() and f["role"]==r["role"] and r["output_sha256"]==hashes[i]
        bad=f["family"]=="composite-tail" and k[1]!="FLINT"
        assert int(r["composite_rejections"])==int(bad) and int(r["calls"])==1+f["factors"].count(",")+bad
        assert int(r["wall"])>=sum(int(r[m]) for m in ("extract","a4","fallback"))
        assert j not in med[k,i];med[k,i][j]=r
        for label,val in (("calls",int(r["calls"])),("inputs",1),("rejected",int(bad))):verdicts[r["role"]+"_"+label]+=val
    assert len(roster())==12 and len(blocks)==60 and len(raw)==12000 and all(set(v)==set(range(5)) for v in med.values())
    assert all(int(b["valid"])==200 for b in blocks)
    values={k:{m:median(int(r[m]) for r in v.values()) for m in METRICS} for k,v in med.items()}
    summary=[];ratios=[];pairs=contrasts(cfg["winners"])
    for group,ids in groups.items():
        strata=defaultdict(list)
        for j,i in enumerate(ids):
            r=cases[i];strata[r["seed"],r["bits"],r["family"]].append(j)
        assert all(len(v)==4 for v in strata.values())
        rng=random.Random("overlap-v1/"+group);draws=[[i for v in strata.values() for i in rng.choices(v,k=4)] for _ in range(5000)]
        for k in roster():
            cap,method,policy=k;b=[r for r in blocks if (int(r["workers"]),r["method"],r["policy"])==k]
            assert len(b)==5
            summary.append(dict(group=group,workers=cap,method=method,policy=policy,inputs=len(ids),
                  **{m+"_us":round(mean(values[k,i][m] for i in ids)/1000,5) for m in METRICS},
                  setup_us=round(median(int(r["setup_ns"]) for r in b)/1e3,4),
                  peak_MiB=round(max(int(r["peak_rss"]) for r in b)/2**20,5)))
        for a,b in pairs:
            for metric in ("wall","cpu","a4"):
                x=[values[a,i][metric] for i in ids];y=[values[b,i][metric] for i in ids]
                boot=sorted(sum(x[j] for j in d)/sum(y[j] for j in d) for d in draws)
                ratios.append(dict(group=group,metric=metric,reference=brief(a),candidate=brief(b),inputs=len(ids),
                              ratio=round(sum(x)/sum(y),6),lo=round(boot[124],6),hi=round(boot[4874],6),
                              wins=sum(l>r for l,r in zip(x,y))))
    save_rows(HERE/"overlap_summary.tsv",summary);save_rows(HERE/"overlap_ratios.tsv",ratios)
    assert len(log)==3*160 and len({(r["method"],r["id"]) for r in log})==len(log)
    paths=[]
    for m in METHODS:
        for family in ("all",*sorted({r["family"] for r in log})):
            g=[r for r in log if r["method"]==m and family in ("all",r["family"])]
            o=[r for r in g if r["split"]=="2"]
            paths.append(dict(method=m,family=family,inputs=len(g),serial=sum(r["split"]=="0" for r in g),
                split=sum(r["split"]=="1" for r in g),scheduled_overlap=len(o),
                measured_overlap=sum(int(r["overlap_ns"])>0 for r in o),
                helper_calls=sum(int(r["helper_small"]) for r in g),
                mean_actual_overlap_us=round(mean(int(r["overlap_ns"]) for r in o)/1000,4) if o else "",
                mean_fallback_overlap_us=round(mean(int(r["fallback_overlap_ns"]) for r in o)/1000,4) if o else ""))
    save_rows(HERE/"overlap_routes.tsv",paths)
    print(dict(verdicts));print([r for r in ratios if r["group"]=="all" and r["metric"]=="wall" and r["candidate"]=="2/routed/overlap24"])
    return summary,ratios,paths,verdicts
if __name__=="__main__":main()
