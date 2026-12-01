"""Audit all paired complete outputs and compare the frozen fixture medians."""
import csv
import gzip
import json
from pathlib import Path
import random
from statistics import mean,median

HERE=Path(__file__).resolve().parent
TRANSFER=HERE.parents[1]/"family_order/transfer"
CONFIGS=(("native_q8",1),("scalar_q8",1),("pipeline_native",1),("pipeline_native",2),
         ("pipeline_scalar",1),("pipeline_scalar",2),("root_cache",1),("root_cache",2),("msiqs",1),("msiqs",2))
CONTRASTS=(
    (("msiqs",1),("native_q8",1)),(("msiqs",1),("scalar_q8",1)),
    (("msiqs",1),("msiqs",2)),(("msiqs",1),("pipeline_native",1)),
    (("msiqs",2),("pipeline_native",2)),(("msiqs",1),("pipeline_scalar",1)),
    (("msiqs",2),("pipeline_scalar",2)),(("msiqs",1),("root_cache",1)),
    (("msiqs",2),("root_cache",2)),
    (("pipeline_native",1),("pipeline_native",2)),(("pipeline_scalar",1),("pipeline_scalar",2)),
    (("native_q8",1),("pipeline_native",1)),(("scalar_q8",1),("pipeline_scalar",1)),
    (("native_q8",1),("pipeline_native",2)),(("scalar_q8",1),("pipeline_scalar",2)),
    (("root_cache",1),("root_cache",2)),(("root_cache",1),("native_q8",1)),
    (("root_cache",1),("scalar_q8",1)),(("root_cache",2),("pipeline_native",2)),
    (("root_cache",2),("pipeline_scalar",2)),(("pipeline_scalar",2),("pipeline_native",2)),
)


def table(path):
    opener=gzip.open if path.suffix==".gz" else open
    with opener(path,"rt") as f:
        return list(csv.DictReader(f,delimiter="\t"))


def save(name,rows):
    with (HERE/name).open("w") as f:
        w=csv.DictWriter(f,list(rows[0]),delimiter="\t",lineterminator="\n")
        w.writeheader();w.writerows(rows)


def main():
    panel={r["n_hex"]:r for r in table(TRANSFER/"inputs.tsv")}
    blocks=table(HERE/"blocks.tsv")
    calls=table(HERE/"calls.tsv.gz")
    with gzip.open(HERE/"receipts.jsonl.gz","rt") as f: receipts=[json.loads(s) for s in f]
    assert len(panel)==24 and len(blocks)==len(receipts)==180 and len(calls)==720
    assert json.loads((HERE/"failures.json").read_text())==[]
    seen_blocks=set();seen=set(); data={}
    raw_endpoints={}
    for b,r in zip(blocks,receipts):
        key=(b["repeat"],b["bits"],b["seed"],b["arm"],b["workers"])
        assert key not in seen_blocks
        seen_blocks.add(key)
        assert tuple(str(r[k]) for k in ("repeat","bits","seed","arm","workers"))==key
        assert r["status"]==b["status"]=="0" and len(r["lines"])==int(b["valid"])==4
        for line in r["lines"]:
            mode,n,p,q,wall,cpu,ps,qs,fac,a4=line.split()
            f=panel[n]
            assert mode=="retained"+b["workers"] and f["p_hex"]==p and f["q_hex"]==q
            assert int(n,16)==int(p,16)*int(q,16) and ps in {"1","2"} and qs in {"1","2"}
            assert int(wall)>=int(fac)+int(a4)>0 and int(cpu)>0
            endpoint=(b["repeat"],(b["arm"],int(b["workers"])),n)
            assert endpoint not in raw_endpoints
            raw_endpoints[endpoint]=(p,q,wall,cpu,ps,qs,fac,a4)
    for r in calls:
        f=panel[r["n_hex"]]
        cfg=(r["arm"],int(r["workers"]))
        key=(r["repeat"],cfg,r["n_hex"])
        assert key not in seen and cfg in CONFIGS
        seen.add(key)
        assert tuple(r[field] for field in ("p_hex","q_hex","wall_ns","cpu_ns",
                     "p_status","q_status","factor_ns","a4_ns"))==raw_endpoints[key]
        assert all(r[k]==f[k] for k in ("group","bits","seed","index","p_hex","q_hex"))
        assert int(r["n_hex"],16)==int(r["p_hex"],16)*int(r["q_hex"],16)
        assert int(r["wall_ns"])>=int(r["factor_ns"])+int(r["a4_ns"])>0
        assert {r["p_status"],r["q_status"]}<={"1","2"}
        if r["group"]=="balanced":data.setdefault((cfg,r["n_hex"]),[]).append(r)
    assert seen==set(raw_endpoints)
    assert len(data)==180 and all(len(rs)==3 for rs in data.values())
    mids={};per_input=[]
    for (cfg,n),rs in data.items():
        m={name:median(int(r[name+"_ns"]) for r in rs)/1e6 for name in ("wall","cpu","factor","a4")}
        mids[cfg,n]=m
        per_input.append(dict(arm=cfg[0],workers=cfg[1],n_hex=n,bits=panel[n]["bits"],seed=panel[n]["seed"],
                              **{s+"_ms":round(t,6) for s,t in m.items()}))
    save("medians.tsv",sorted(per_input,key=lambda r:(r["bits"],r["seed"],r["n_hex"],r["arm"],r["workers"])))
    summary=[];ratios=[]
    for width in ("pooled","198","200","206"):
        ids=sorted(n for n,f in panel.items() if f["group"]=="balanced" and
                   (width=="pooled" or f["bits"]==width))
        strata=sorted({(panel[n]["bits"],panel[n]["seed"]) for n in ids})
        groups=[[i for i,n in enumerate(ids) if (panel[n]["bits"],panel[n]["seed"])==k] for k in strata]
        assert all(len(g)==3 for g in groups)
        rng=random.Random(1700367)
        draws=[sum((rng.choices(g,k=len(g)) for g in groups),[]) for _ in range(5000)]
        times={}
        for cfg in CONFIGS:
            records=[b for b in blocks if (b["arm"],int(b["workers"]))==cfg and
                     (width=="pooled" or b["bits"]==width)]
            times[cfg]=[mids[cfg,n]["wall"] for n in ids]
            val={k+"_ms":round(mean(mids[cfg,n][k] for n in ids),6) for k in ("wall","cpu","factor","a4")}
            summary.append(dict(bits=width,arm=cfg[0],workers=cfg[1],inputs=len(ids),**val,
                                peak_MiB=round(max(int(b["peak_rss_bytes"]) for b in records)/2**20,3),
                                fallback_blocks=sum("fallback" in b["diagnostic"].lower() for b in records)))
        for ref,cand in CONTRASTS:
            x,y=times[ref],times[cand]
            samples=sorted(sum(x[i] for i in draw)/sum(y[i] for i in draw) for draw in draws)
            ratios.append(dict(bits=width,ref=ref[0],ref_workers=ref[1],candidate=cand[0],workers=cand[1],
                               ratio=round(sum(x)/sum(y),6),lo95=round(samples[124],6),hi95=round(samples[4874],6),
                               quicker_inputs=sum(b<a for a,b in zip(x,y)),inputs=len(ids)))
    save("summary.tsv",summary);save("ratios.tsv",ratios)
    print("540 scored and 180 warm complete factorizations; 1440 successful A4 verdicts")


if __name__=="__main__":main()
