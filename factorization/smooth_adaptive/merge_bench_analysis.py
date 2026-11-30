"""Analyze all planned merged-kernel outputs and the predeclared paired contrasts."""
from collections import Counter,defaultdict
import json
import math
import random
from statistics import median,mean
from study import HERE, read_rows, save_rows, canon, sha

METRICS=("wall_ns","extract_ns","cpu_ns","a4_ns","fallback_ns")

def main():
    cfg=json.loads((HERE/"merge_pins.json").read_text())
    cases={r["id"]:r for r in read_rows(HERE/"merge_inputs.tsv.gz")}
    inputs=[i for i,r in cases.items() if r["role"]=="formal"]
    assert len(inputs)==160 and len(cases)==200
    hashes={}
    for i,r in cases.items():
        factors=[a.split("^") for a in r["factors"].split(",")]
        assert math.prod(int(p,16)**int(e) for p,e in factors)==int(r["n_hex"],16)
        hashes[i]=sha(canon(r["factors"]).encode())
    raw=read_rows(HERE/"merge_calls.tsv.gz");blocks=read_rows(HERE/"merge_blocks.tsv")
    by=defaultdict(dict);verdicts=Counter()
    for r in raw:
        i=r["id"];cap=r["workers"];arm=r["arm"];rep=int(r["rep"])
        assert arm in cfg["eligible"][cap] and cases[i]["role"]==r["role"]
        expected=cases[i]["family"]=="composite-tail" and arm!="f5"
        assert r["output_sha256"]==hashes[i] and int(r["composite_rejections"])==expected
        assert int(r["a4_calls"])==1+cases[i]["factors"].count(",")+expected
        assert int(r["wall_ns"])>=sum(int(r[m]) for m in ("extract_ns","a4_ns","fallback_ns"))
        assert rep not in by[cap,arm,i]
        by[cap,arm,i][rep]=r;verdicts["requests_"+r["role"]]+=1;verdicts["a4_"+r["role"]]+=int(r["a4_calls"])
        verdicts["rejections_"+r["role"]]+=int(r["composite_rejections"])
    planned=5*sum(map(len,cfg["eligible"].values()))
    assert len(blocks)==planned and len(raw)==planned*len(cases)
    assert all(len(v)==5 for v in by.values()) and all(int(b["returned"])==200 for b in blocks)
    per={k:{m:median(int(r[m]) for r in v.values()) for m in METRICS} for k,v in by.items()}
    groups={"all":inputs};summary=[];ratios=[];scaling=[]
    for key in ("family","bits"):
        for val in sorted({cases[i][key] for i in inputs}):groups[val]=[i for i in inputs if cases[i][key]==val]
    for group,ids in groups.items():
        strata=defaultdict(list)
        for j,i in enumerate(ids):
            r=cases[i];strata[r["seed"],r["family"],r["bits"]].append(j)
        assert all(len(a)==4 for a in strata.values())
        rng=random.Random("smooth-merge-ci/"+group)
        draws=[[i for v in strata.values() for i in rng.choices(v,k=4)] for _ in range(5000)]
        def paired(x,y):
            boot=sorted(sum(x[j] for j in draw)/sum(y[j] for j in draw) for draw in draws)
            return dict(ratio=round(sum(x)/sum(y),6),lo=round(boot[124],6),hi=round(boot[4874],6),
                        wins=sum(a>b for a,b in zip(x,y)))
        for cap,arms in cfg["eligible"].items():
            for arm in arms:
                rec=[b for b in blocks if b["arm"]==arm and b["workers"]==cap]
                assert len(rec)==5
                summary.append(dict(group=group,workers=cap,arm=arm,inputs=len(ids),
                    **{m[:-2]+"us":round(mean(per[cap,arm,i][m] for i in ids)/1000,5) for m in METRICS},
                    setup_us=round(median(int(b["setup_ns"]) for b in rec)/1e3,3),
                    peak_MiB=round(max(int(b["peak_rss_bytes"]) for b in rec)/2**20,5)))
            for metric in ("wall_ns","extract_ns"):
                for ref in dict.fromkeys(["k4",cfg["winners"][cap][metric+"_ref"],cfg["winners"][cap][metric+"_rust"]]):
                    x=[per[cap,ref,i][metric] for i in ids];y=[per[cap,"merged",i][metric] for i in ids]
                    ratios.append(dict(group=group,workers=cap,metric=metric,reference=ref,candidate="merged",inputs=len(ids),**paired(x,y)))
        for arm in sorted(set(cfg["eligible"]["1"])&set(cfg["eligible"]["2"])):
            for metric in ("wall_ns","extract_ns","cpu_ns"):
                x=[per["1",arm,i][metric] for i in ids];y=[per["2",arm,i][metric] for i in ids]
                scaling.append(dict(group=group,arm=arm,metric=metric,inputs=len(ids),**paired(x,y)))
    save_rows(HERE/"merge_summary.tsv",summary);save_rows(HERE/"merge_ratios.tsv",ratios);save_rows(HERE/"merge_scaling.tsv",scaling)
    for r in ratios:
        if r["group"]=="all" and r["workers"]=="2":print(r)
    print(dict(verdicts));return summary,ratios,scaling,verdicts

if __name__=="__main__":main()
