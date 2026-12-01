"""Measure each backend's context start and process high-water mark in isolation."""
import argparse
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from time import perf_counter_ns

import run


def peak():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def child(arm, args):
    panel = run.rows()
    a4 = run.a4_verifier(args.a4)
    for prime in (int(panel[0]["p"]), int(panel[0]["q"])):
        if a4(prime>>64,prime%(2**64)) not in (1,2):
            raise ValueError("A4 warm-up failed")
    baseline = peak()
    start = perf_counter_ns()
    s = run.api.Api(run.library(arm,args))
    init_ns = perf_counter_ns()-start
    initialized = peak()
    try:
        first = run.measure(s,arm,panel[0],a4)["service_ns"]
        warmed = peak()
        count = 0
        for r in panel:
            if r["split"]=="fresh":
                run.measure(s,arm,r,a4)
                count += 1
        if count!=30:
            raise ValueError("holdout incomplete")
        after = peak()
    finally:
        s.close()
    return dict(inputs=count,baseline_bytes=baseline,initialized_bytes=initialized,
                warm_bytes=warmed,panel_bytes=after,panel_growth_bytes=after-baseline,
                load_init_ns=init_ns,first_call_ns=first)


def parent(args):
    run.ensure_pinned(args)
    records = []
    for rep, sequence in enumerate((run.ARMS,run.ARMS[::-1])):
        for arm in sequence:
            cmd = [sys.executable,"-B",str(Path(__file__).resolve()),"--arm",arm]
            for key in ("native","refs","a4"):
                cmd.extend(["--"+key,str(getattr(args,key))])
            with subprocess.Popen(cmd,stdout=subprocess.PIPE,text=True) as proc:
                data = proc.stdout.read()
                _, status, usage = os.wait4(proc.pid,0)
                proc.returncode=os.waitstatus_to_exitcode(status)
                if proc.returncode:
                    raise subprocess.CalledProcessError(proc.returncode,cmd)
            records.append(dict(rep=rep,arm=arm,**json.loads(data),whole_process_bytes=usage.ru_maxrss))
    run.save("memory.tsv",records)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("native","refs","a4"):
        p.add_argument("--"+name,required=True,type=Path)
    p.add_argument("--arm",choices=run.ARMS)
    args=p.parse_args()
    if sys.platform!="darwin":
        raise SystemExit("this measurement records Darwin RSS in bytes")
    if args.arm:
        print(json.dumps(child(args.arm,args)))
    else:
        parent(args)
