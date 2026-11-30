"""Independent comparison of overlapping A4 decisions, with separate diagnostic replay."""
import gzip
import json
import os
from pathlib import Path
import random
from statistics import median
import subprocess
import sys
import time
from collections import Counter,defaultdict
from end_bench import PROVIDERS,DRIVER as OLD, METRICS
from study import HERE,BUILD,A4,FILES,canon,freeze,read_rows,save_rows,sha

NEW=BUILD/"driver_a4_overlap"
METHODS=("routed","carry","FLINT")

def roster():
    return [(cap,m,p) for cap in (1,2) for m in METHODS for p in (("serial",) if cap==1 else ("serial","guard40","overlap24"))]

def previous():
    inputs={r["id"] for r in read_rows(HERE/"end_inputs.tsv.gz") if r["role"]=="formal"}
    data=defaultdict(list)
    for r in read_rows(HERE/"end_calls.tsv.gz"):
        if r["method"] in ("routed","carry") and r["role"]=="formal":
            k=int(r["workers"]),r["method"],r["policy"]
            data[k,r["id"]].append(int(r["wall"]))
    result={}
    for cap in (1,2):
        arms={k for k,i in data if k[0]==cap}
        assert all(len(data[k,i])==5 for k in arms for i in inputs)
        result[str(cap)]=list(min(arms,key=lambda k:(sum(median(data[k,i]) for i in inputs),k[1],k[2])))
    return result

def pins():
    paths=[NEW,OLD,A4,FILES["ref"],*(v[1] for k,v in PROVIDERS.items() if k in METHODS)]
    names=("overlap_protocol.md","overlap_layout.md","overlap_panel.py","overlap_panel.json","overlap_inputs.tsv.gz",
           "overlap_bench.py","overlap_analysis.py","end_bench.py","end_calls.tsv.gz","end_pins.json","study.py",
           "a4_overlap_build.json","a4_overlap_check.json")
    src={n:sha((HERE/n).read_bytes()) for n in names}
    assert json.loads((HERE/"end_pins.json").read_text())["sha256"][OLD.name]==sha(OLD.read_bytes())
    return dict(sha256={**src,**{p.name:sha(p.read_bytes()) for p in paths}},roster=roster(),winners=previous())

def block(cases,rep,cap,method,policy,ledger):
    arm,provider=PROVIDERS[method]
    exe=NEW if policy=="overlap24" else OLD
    args=[exe,provider,FILES["ref"],A4,arm[0],arm[1:],str(cap)]
    env=os.environ.copy();env.pop("SA_A4_SPANS",None);env.pop("SA_A4_LEDGER",None)
    env["SA_A4_POLICY"]=policy
    if ledger:env.update(SA_A4_SPANS="1",SA_A4_LEDGER="1")
    start=time.monotonic_ns()
    try:
        p=subprocess.run(args,input="".join(r["n_hex"]+"\n" for r in cases),capture_output=True,env=env,text=True,timeout=180)
    except subprocess.TimeoutExpired:
        freeze(HERE/"overlap_failure.json",dict(rep=rep,cap=cap,method=method,policy=policy,exit="timeout"));raise
    elapsed=time.monotonic_ns()-start
    if p.returncode:
        freeze(HERE/"overlap_failure.json",dict(rep=rep,cap=cap,method=method,policy=policy,
               received=len(p.stdout.splitlines()),exit=p.returncode,stderr=p.stderr[:600]));raise RuntimeError(p.stderr)
    first,*lines,last=p.stdout.splitlines()
    t,setup,initial,srss=first.split("\t");tail,rss=last.split("\t")
    assert t=="setup" and tail=="rss" and len(lines)==len(cases)
    rows=[]
    for case,line in zip(cases,lines):
        wall,cpu,core,a4,fb,calls,rejected,vec=line.split("\t")
        factors=canon(vec);assert factors==case["factors"]
        bad=case["family"]=="composite-tail" and method!="FLINT"
        assert int(rejected)==int(bad) and int(calls)==1+factors.count(",")+bad
        assert int(wall)>=int(core)+int(a4)+int(fb) and min(int(core),int(a4),int(cpu))>0
        rows.append(dict(id=case["id"],role=case["role"],rep=rep,workers=cap,method=method,policy=policy,
            wall=wall,extract=core,a4=a4,fallback=fb,cpu=cpu,calls=calls,composite_rejections=rejected,
            output_sha256=sha(factors.encode())))
    b=dict(rep=rep,workers=cap,method=method,policy=policy,valid=len(rows),setup_ns=setup,
           initial_rss=initial,setup_rss=srss,peak_rss=rss,block_ns=elapsed)
    return rows,b,p.stderr

def verify():
    cfg=pins()
    assert json.loads((HERE/"overlap_pins.json").read_text())==json.loads(json.dumps(cfg))

def run():
    verify();cases=read_rows(HERE/"overlap_inputs.tsv.gz");rows=[];blocks=[]
    for rep in range(5):
        rng=random.Random(f"overlap-997/v1/{rep}")
        jobs=roster();rng.shuffle(jobs)
        warm=[r for r in cases if r["role"]=="warm"];formal=[r for r in cases if r["role"]=="formal"]
        rng.shuffle(warm);rng.shuffle(formal);order=warm+formal
        for cap,method,policy in jobs:
            rs,b,_=block(order,rep,cap,method,policy,False)
            rows.extend(rs);blocks.append(b)
        print("Overlap rotation",rep+1,"complete",flush=True)
    save_rows(HERE/"overlap_calls.tsv.gz",rows);save_rows(HERE/"overlap_blocks.tsv",blocks)

def diagnostics():
    verify();cases=[r for r in read_rows(HERE/"overlap_inputs.tsv.gz") if r["role"]=="formal"];result=[]
    raw=[]
    for method in METHODS:
        rows,_,stderr=block(cases,-1,2,method,"overlap24",True)
        logs={"A4_SHARDS":{},"A4_SPANS":{}}
        for line in stderr.splitlines():
            parts=line.split()
            if parts and parts[0] in logs:
                hdr,n,*nums=parts
                assert n not in logs[hdr]
                logs[hdr][n]=list(map(int,nums));raw.append(f"{method}\t"+line)
        for case,row in zip(cases,rows):
            factors=[int(s.split("^")[0],16) for s in case["factors"].split(",")]
            small=sum(p<=997 for p in factors);tail=small<len(factors)
            split,caller,helper,calls,rejs=logs["A4_SHARDS"][case["n_hex"]]
            assert split==(2 if tail and small>=24 else int(small>=40))
            assert caller+helper==small and calls==int(row["calls"]) and rejs==int(row["composite_rejections"])
            assert split!=2 or helper==small
            helper_ns,tail_ns,overlap_ns,fb_ns=logs["A4_SPANS"][case["n_hex"]]
            assert 0<=overlap_ns<=min(tail_ns,helper_ns) and 0<=fb_ns<=overlap_ns
            result.append(dict(id=case["id"],family=case["family"],bits=case["bits"],method=method,split=split,
                small=small,caller_small=caller,helper_small=helper,calls=calls,rejections=rejs,helper_ns=helper_ns,
                tail_ns=tail_ns,overlap_ns=overlap_ns,fallback_overlap_ns=fb_ns))
    save_rows(HERE/"overlap_ledger.tsv.gz",result)
    (HERE/"overlap_trace.txt.gz").write_bytes(gzip.compress(("\n".join(raw)+"\n").encode(),mtime=0))
    print(Counter((r["method"],r["split"]) for r in result))

if __name__=="__main__":
    {"freeze":lambda:freeze(HERE/"overlap_pins.json",pins()),"run":run,"ledger":diagnostics}[sys.argv[1]]()
