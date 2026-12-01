"""Summarize complete calls and compare paired observations within the two seeds."""
import csv
import gzip
import json
import random
import statistics as st
from collections import defaultdict
from pathlib import Path
from math import prod

HERE=Path(__file__).resolve().parent


def rows(name):
    path=HERE/name
    opener=gzip.open if name.endswith(".gz") else open
    with opener(path,"rt") as f:
        return list(csv.DictReader(f,delimiter="\t"))


def write(name,values):
    with (HERE/name).open("w") as f:
        out=csv.DictWriter(f,list(values[0]),delimiter="\t",lineterminator="\n")
        out.writeheader()
        out.writerows(values)


def main():
    panel={(r["seed"],r["group"],r["index"]):r for r in rows("inputs.tsv")}
    obs=rows("calls.tsv.gz")
    blocks=rows("blocks.tsv")
    assert len(obs)==546 and len(blocks)==78
    assert all(r["status"]=="0" and int(r["valid"])==7 for r in blocks)
    assert json.loads((HERE/"failures.json").read_text())==[]
    seen=set()
    calls=defaultdict(list)
    for r in obs:
        key=(r["seed"],r["group"],r["index"])
        f=panel[key]
        assert all(r[k]==f[k] for k in ("n_hex","p_hex","q_hex"))
        assert int(r["n_hex"],16)==prod(int(r[k],16) for k in ("p_hex","q_hex"))
        assert r["p_status"] in ("1","2") and r["q_status"] in ("1","2")
        task=(r["arm"],int(r["workers"]))
        identity=(*task,r["repeat"],*key)
        assert identity not in seen
        seen.add(identity)
        if r["group"]=="balanced":calls[task,key].append(r)
    tasks=sorted({t for t,_ in calls})
    ids=sorted(k for k in panel if k[1]=="balanced")
    data={}; result=[]
    for task in tasks:
        metrics={}
        for meas in ("wall_ns","cpu_ns","factor_ns","a4_ns"):
            metrics[meas]=[]
            for k in ids:
                batch=calls[task,k]
                assert len(batch)==3
                metrics[meas].append(st.median(int(r[meas]) for r in batch)/1e6)
        data[task]=metrics["wall_ns"]
        arm,cap=task
        peak=max(int(r["peak_rss_bytes"]) for r in blocks if (r["arm"],int(r["workers"]))==task)
        result.append(dict(arm=arm,workers=cap,inputs=len(ids),
                           mean_ms=round(st.mean(data[task]),3),median_ms=round(st.median(data[task]),3),
                           cpu_ms=round(st.mean(metrics["cpu_ns"]),3),
                           backend_ms=round(st.mean(metrics["factor_ns"]),3),
                           a4_ms=round(st.mean(metrics["a4_ns"]),5),rss_MiB=round(peak/2**20,3)))
    write("summary.tsv",result)
    strata=[[i for i,k in enumerate(ids) if k[0]==s] for s in sorted({k[0] for k in ids})]
    rng=random.Random(711035)
    samples=[sum((rng.choices(g,k=len(g)) for g in strata),[]) for _ in range(5000)]
    contrasts=[(("vo_q9",1),t) for t in tasks if t!=("vo_q9",1)]
    contrasts += [((a,1),(a,2)) for a,c in tasks if c==2]
    for cap in (1,2):
        contrasts += [((a,cap),("root_cache",cap)) for a in ("msiqs","tifa","yama")]
    stats=[]
    for left,right in contrasts:
        x,y=data[left],data[right]
        sims=sorted(sum(x[i] for i in pick)/sum(y[i] for i in pick) for pick in samples)
        stats.append(dict(reference=left[0],ref_workers=left[1],candidate=right[0],workers=right[1],
                          reference_over_candidate=round(sum(x)/sum(y),5),
                          lo95=round(sims[124],5),hi95=round(sims[4874],5),
                          quicker_inputs=sum(b<a for a,b in zip(x,y))))
    write("ratios.tsv",stats)
    print("468 scored and 78 warm calls verified, 13 solver/worker combinations")


if __name__=="__main__":
    main()
