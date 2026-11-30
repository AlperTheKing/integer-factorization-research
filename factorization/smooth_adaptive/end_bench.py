"""Fourth independent panel, matched verification policies and width-aware routing."""
import csv
from collections import defaultdict
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics as st
import subprocess
import sys
import time
import tempfile

import panel
from study import HERE, BUILD, FILES, A4, canon, freeze, read_rows, save_rows, sha

DRIVER=BUILD/"driver_a4_parallel"
PROVIDERS={"interval":("k4",FILES["kernel"]), "routed":("k5",BUILD/"libsa_routed.dylib"),
           "wide":("k4",BUILD/"libsa_wide.dylib"), "carry":("r3",FILES["kernel"]),
           "parallel-carry":("r11",FILES["kernel"]), "FLINT":("f5",FILES["kernel"])}
METRICS=("wall","extract","a4","fallback","cpu")


def gen():
    def supports(rows):
        return (set(r["n_hex"] for r in rows),{s.split("^")[0] for r in rows for s in r["factors"].split(",")
                if int(s.split("^")[0],16)>997})
    prior=[supports(read_rows(HERE/f"{name}_inputs.tsv.gz")) for name in ("discovery","confirmation","merge")]
    prior_primes={int(h,16) for _,ps in prior for h in ps}
    original=panel.proven_prime
    def draw(bits,rng,cert,used):
        used.update(prior_primes)
        return original(bits,rng,cert,used)
    panel.SEEDS={"end":(1871693,1871801)}
    panel.proven_prime=draw
    with tempfile.TemporaryDirectory() as t:
        panel.HERE=Path(t); panel.generate()
        src=Path(t)/"end_inputs.tsv.gz"; xs=supports(read_rows(src))
        assert all(not xs[k].intersection(v[k]) for v in prior for k in (0,1))
        dest=HERE/src.name
        if dest.exists() and dest.read_bytes()!=src.read_bytes():
            # The first pre-timing draw lacked the three earlier panels' prime exclusions.
            assert sha(dest.read_bytes())=="6ab0f35cdae0fbc533dcddc7b3eb3099f5af6f6f84c2e90198854140661868b9"
        dest.write_bytes(src.read_bytes())
    print("New products and large prime labels disjoint from all previous three panels")


def roster():
    return [(w,m,p) for w in (1,2) for m in PROVIDERS if (w==1 and m!="parallel-carry") or (w==2 and m!="wide")
            for p in (["serial"] if w==1 else ["serial","guard40"])]


def pins():
    paths=[DRIVER,A4,FILES["ref"],*(path for _,path in PROVIDERS.values()),
           *(HERE/n for n in ["end_protocol.md","end_inputs.tsv.gz","end_bench.py","routed_build.json",
                               "route_rule.rs","routed_check.json","driver.c","a4_parallel_build.json",
                               "a4_parallel_check.json"])]
    return {"sha256":{p.name:sha(p.read_bytes()) for p in paths},"roster":roster()}


def run():
    data=pins()
    assert json.loads((HERE/"end_pins.json").read_text())==json.loads(json.dumps(data))
    records=read_rows(HERE/"end_inputs.tsv.gz"); rows=[]; blocks=[]
    for rep in range(5):
        rng=random.Random(f"smooth-end-jobs/{rep}")
        jobs=roster(); rng.shuffle(jobs)
        warm=[r for r in records if r["role"]=="warm"]; formal=[r for r in records if r["role"]=="formal"]
        rng.shuffle(warm); rng.shuffle(formal)
        order=warm+formal
        payload="".join(r["n_hex"]+"\n" for r in order)
        for workers,method,policy in jobs:
            arm,path=PROVIDERS[method]
            cmd=[DRIVER,path,FILES["ref"],A4,arm[0],arm[1:],str(workers)]
            env=dict(os.environ,SA_A4_POLICY=policy)
            start=time.monotonic_ns()
            p=subprocess.run(cmd,input=payload,text=True,capture_output=True,env=env,timeout=180)
            elapsed=time.monotonic_ns()-start
            if p.returncode: raise RuntimeError((rep,workers,method,policy,p.returncode,p.stderr[:400]))
            hdr,*rs,last=p.stdout.splitlines()
            _,setup,initial,setup_rss=hdr.split("\t"); _,peak=last.split("\t")
            assert len(rs)==len(order)
            for case,r in zip(order,rs):
                wall,cpu,core,at,fb,calls,rejected,factors=r.split("\t")
                factorlist=canon(factors)
                assert factorlist==case["factors"] and int(calls)==factorlist.count(",")+1+int(rejected)
                assert int(rejected)==(case["family"]=="composite-tail" and method!="FLINT")
                assert int(wall)>=int(core)+int(at)+int(fb)
                rows.append(dict(id=case["id"],role=case["role"],rep=rep,workers=workers,method=method,
                    policy=policy,wall=wall,extract=core,a4=at,fallback=fb,cpu=cpu,calls=calls,
                    composite_rejections=rejected,output_sha256=sha(factorlist.encode())))
            blocks.append(dict(rep=rep,workers=workers,method=method,policy=policy,valid=len(rs),
                setup_ns=setup,initial_rss=initial,setup_rss=setup_rss,peak_rss=peak,block_ns=elapsed))
        print("Complete deployment comparison",rep+1,"of 5",flush=True)
    save_rows(HERE/"end_calls.tsv.gz",rows); save_rows(HERE/"end_blocks.tsv",blocks)


def analyze():
    cases={r["id"]:r for r in read_rows(HERE/"end_inputs.tsv.gz")}
    rows=read_rows(HERE/"end_calls.tsv.gz"); blocks=read_rows(HERE/"end_blocks.tsv")
    groups=defaultdict(list)
    for i,r in cases.items():
        assert math.prod(int(p,16)**int(e) for p,e in (s.split("^") for s in r["factors"].split(",")))==int(r["n_hex"],16)
        if r["role"]=="formal":
            for k in ("all",r["bits"],r["family"]): groups[k].append(i)
    values=defaultdict(dict)
    for r in rows:
        assert r["output_sha256"]==sha(cases[r["id"]]["factors"].encode())
        k=(int(r["workers"]),r["method"],r["policy"],r["id"])
        assert int(r["rep"]) not in values[k]
        values[k][int(r["rep"])]=r
    assert all(set(v)==set(range(5)) for v in values.values())
    mids={k:{m:st.median(int(r[m]) for r in rs.values()) for m in METRICS} for k,rs in values.items()}
    pairs=[((1,"carry","serial"),(1,"routed","serial")),((2,"carry","serial"),(2,"carry","guard40")),
           ((2,"carry","guard40"),(2,"routed","guard40")),((1,"routed","serial"),(2,"routed","guard40")),
           ((1,"interval","serial"),(1,"wide","serial")),((2,"routed","serial"),(2,"routed","guard40")),
           ((2,"parallel-carry","guard40"),(2,"carry","guard40")),
           ((1,"FLINT","serial"),(1,"routed","serial")),((2,"FLINT","guard40"),(2,"routed","guard40"))]
    summary=[]; ratios=[]
    for group,ids in groups.items():
        strata=defaultdict(list)
        for j,i in enumerate(ids):
            r=cases[i];strata[r["seed"],r["family"],r["bits"]].append(j)
        rng=random.Random(f"smooth-end-draws/{group}")
        draws=[[j for ix in strata.values() for j in rng.choices(ix,k=len(ix))] for _ in range(5000)]
        for w,method,policy in roster():
            b=[r for r in blocks if (int(r["workers"]),r["method"],r["policy"])==(w,method,policy)]
            assert len(b)==5 and all(int(r["valid"])==len(cases) for r in b)
            summary.append(dict(group=group,workers=w,method=method,policy=policy,inputs=len(ids),
                  **{m+"_us":round(st.mean(mids[w,method,policy,i][m] for i in ids)/1000,5) for m in METRICS},
                  peak_MiB=round(max(int(r["peak_rss"]) for r in b)/2**20,3),
                  setup_us=round(st.median(int(r["setup_ns"]) for r in b)/1000,2)))
        for a,b in pairs:
            for m in ("wall","extract","a4"):
                x=[mids[*a,i][m] for i in ids]; y=[mids[*b,i][m] for i in ids]
                boot=sorted(sum(x[j] for j in ix)/sum(y[j] for j in ix) for ix in draws)
                ratios.append(dict(group=group,metric=m,reference="/".join(map(str,a)),
                    candidate="/".join(map(str,b)),inputs=len(ids),ratio=round(sum(x)/sum(y),6),
                    lo=round(boot[124],6),hi=round(boot[4874],6),wins=sum(l>r for l,r in zip(x,y))))
    save_rows(HERE/"end_summary.tsv",summary)
    save_rows(HERE/"end_ratios.tsv",ratios)
    print(len(rows),"warm plus formal calls;",sum(int(r["calls"]) for r in rows),"actual A4 decisions")


if __name__=="__main__":
    {"panel":gen,"freeze":lambda:freeze(HERE/"end_pins.json",pins()),"run":run,"analysis":analyze}[sys.argv[1]]()
