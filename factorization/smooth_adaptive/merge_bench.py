"""Time the planned merged-certificate comparison using the pinned A4 driver."""
import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
import random
from statistics import median
import subprocess
import time

from study import FILES, HERE, canon, freeze, read_rows, save_rows, sha

def selection():
    original=json.loads((HERE/"selection.json").read_text())["winners"]
    formal={r["id"] for r in read_rows(HERE/"discovery_inputs.tsv.gz") if r["role"]=="formal"}
    raw=read_rows(HERE/"discovery_calls.tsv.gz")
    out={}; roster={}
    by=defaultdict(list)
    for r in raw:
        if r["role"]=="formal":
            for metric in ("wall_ns","extract_ns"):
                by[r["workers"],r["arm"],r["id"],metric].append(int(r[metric]))
    for cap in ("1","2"):
        arms={r["arm"] for r in raw if r["workers"]==cap}
        out[cap]={}
        for metric in ("wall_ns","extract_ns"):
            for tag in ("ref","rust"):
                eligible=[a for a in arms if a.startswith("k")==(tag=="rust") and not (metric=="extract_ns" and a=="f5")]
                assert all(len(by[cap,arm,i,metric])==5 for arm in eligible for i in formal)
                out[cap][metric+"_"+tag]=min(eligible,key=lambda a:(sum(median(by[cap,a,i,metric]) for i in formal),a))
        assert out[cap]==original[cap]
    for cap in ("1","2"):
        strongest_caps={out["2"][m+"_ref"] for m in ("wall_ns","extract_ns")}
        if cap=="1":
            strongest_caps={dict(r10="r2",r11="r3").get(a,a) for a in strongest_caps}
        roster[cap]=sorted(set(out[cap].values())|strongest_caps|{"k4","merged"})
    return out,roster

def config(library,method,evidence):
    old=json.loads((HERE/"measurement_pins.json").read_text())["sha256"]
    assert all(sha(FILES.get(name,HERE/name).read_bytes())==v for name,v in old.items())
    winners,roster=selection()
    files={k:sha((HERE/k).read_bytes()) for k in ("merge_protocol.md","merge_panel.py","merge_panel.json","merge_inputs.tsv.gz",
           "merge_bench.py","merge_bench_analysis.py","measurement_pins.json","selection.json","discovery_calls.tsv.gz")}
    files.update({p.name:sha(p.read_bytes()) for p in evidence})
    return dict(merged_binary=sha(library.read_bytes()),merged_method=method,sha256=files,eligible=roster,winners=winners)

def run(cfg,path,method):
    cases=read_rows(HERE/"merge_inputs.tsv.gz")
    rows=[];blocks=[]
    for rep in range(5):
        jobs=[(int(w),a) for w,arms in cfg["eligible"].items() for a in arms]
        rng=random.Random(f"adaptive-997-merge/{rep}");rng.shuffle(jobs)
        warm=[r for r in cases if r["role"]=="warm"]; formal=[r for r in cases if r["role"]=="formal"]
        rng.shuffle(warm);rng.shuffle(formal);order=warm+formal
        stream="".join(r["n_hex"]+"\n" for r in order)
        for cap,arm in jobs:
            mode,idx=("k",str(method)) if arm=="merged" else (arm[:1],arm[1:])
            provider=path if arm=="merged" else FILES["kernel"]
            cmd=[str(FILES["driver"]),str(provider),str(FILES["ref"]),str(FILES["A4"]),mode,idx,str(cap)]
            started=time.monotonic_ns()
            try:
                proc=subprocess.run(cmd,input=stream,text=True,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired:
                freeze(HERE/"merge_failure.json",dict(rep=rep,arm=arm,cap=cap,status="timeout"));raise
            outer=time.monotonic_ns()-started
            if proc.returncode:
                freeze(HERE/"merge_failure.json",dict(rep=rep,arm=arm,cap=cap,exit=proc.returncode,
                       received=len(proc.stdout.splitlines()),stderr=proc.stderr[:500]));raise RuntimeError(proc.stderr)
            setup,*lines,end=proc.stdout.splitlines(); tag,s,entry,srss=setup.split("\t");last,rss=end.split("\t")
            assert tag=="setup" and last=="rss" and len(lines)==len(order)==200
            blocks.append(dict(rep=rep,workers=cap,arm=arm,returned=len(lines),setup_ns=s,
                               entry_rss_bytes=entry,setup_rss_bytes=srss,peak_rss_bytes=rss,block_ns=outer))
            for r,line in zip(order,lines):
                wall,cpu,core,a4,fb,checks,rejects,vec=line.split("\t")
                truth=canon(vec); assert truth==r["factors"]
                want=r["family"]=="composite-tail" and arm!="f5"
                assert int(rejects)==int(want) and int(checks)==1+truth.count(",")+int(want)
                assert int(wall)>=int(core)+int(a4)+int(fb) and min(int(a4),int(cpu),int(core))>0
                rows.append(dict(id=r["id"],role=r["role"],rep=rep,workers=cap,arm=arm,wall_ns=wall,cpu_ns=cpu,
                    extract_ns=core,a4_ns=a4,fallback_ns=fb,a4_calls=checks,composite_rejections=rejects,
                    output_sha256=sha(truth.encode())))
        print("Merge rotation",rep+1,"complete",flush=True)
    save_rows(HERE/"merge_calls.tsv.gz",rows);save_rows(HERE/"merge_blocks.tsv",blocks)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","run"));parser.add_argument("--merged",type=Path,required=True)
    parser.add_argument("--method",type=int,required=True);parser.add_argument("--evidence",type=Path,nargs="+",required=True)
    a=parser.parse_args();cfg=config(a.merged,a.method,a.evidence)
    if a.action=="freeze":freeze(HERE/"merge_pins.json",cfg);print(cfg["eligible"]);return
    assert json.loads((HERE/"merge_pins.json").read_text())==cfg
    run(cfg,a.merged,a.method)

if __name__=="__main__": main()
