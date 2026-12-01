"""Charge the primary two-input replay for deriving its masks from the original source."""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from replay import HERE, MASK, bind, install, labels, pack, Solver


def main():
    ap=argparse.ArgumentParser()
    for name in ("vo_source","flint","compiled_replay","a4","output"):
        ap.add_argument(name,type=Path)
    args=ap.parse_args()
    costs={}
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        sample,full,masks=tmp/"sample",tmp/"full",tmp/"masks"
        start=time.perf_counter_ns()
        subprocess.run([sys.executable,str(HERE/"capture/capture.py"),"--source",str(args.vo_source),
                        "--flint",str(args.flint),"--output",str(sample),"--full-count","2",
                        "--full-output",str(full)],env=env,check=True,stdout=subprocess.DEVNULL)
        costs["capture_build_observe_check_compress_ns"]=time.perf_counter_ns()-start
        start=time.perf_counter_ns()
        binary=tmp/"grid"
        subprocess.run(["rustc","--edition=2021","-D","warnings","-C","opt-level=3","-C","overflow-checks=yes",
                        "-C","no-vectorize-loops","-C","no-vectorize-slp",str(HERE/"truth/grid.rs"),"-o",str(binary)],
                       check=True)
        costs["build_grid_oracle_ns"]=time.perf_counter_ns()-start
        start=time.perf_counter_ns()
        eligible=tmp/"eligible.tsv"
        with subprocess.Popen(["gzip","-dc",str(full/"polys.tsv.gz")],stdout=subprocess.PIPE) as unpack:
            subprocess.run([str(binary),str(full/"bases.tsv"),str(eligible),str(tmp/"counts.tsv"),"crosscheck-first"],
                           stdin=unpack.stdout,check=True,env=env)
            if unpack.wait(): raise ValueError("capture decompression")
        costs["oracle_and_decompression_ns"]=time.perf_counter_ns()-start
        start=time.perf_counter_ns()
        pack(full/"polys.tsv.gz",full/"bases.tsv",eligible,masks)
        costs["pack_ns"]=time.perf_counter_ns()-start
        costs["mask_bytes"]=sum(f.stat().st_size for f in masks.glob("*.mask"))
        refs=labels()
        start=time.perf_counter_ns()
        a4=bind(c.CDLL(str(args.a4.resolve())),"a4pair_verdict",[c.c_uint64,c.c_uint64],c.c_int)
        arm=Solver("prepaid",args.compiled_replay/"prepaid.dylib")
        tables=install(arm,masks,refs)
        costs["load_ns"]=time.perf_counter_ns()-start
        try:
            start=time.perf_counter_ns()
            for n,p,q in refs.values():
                d,_=arm.factor(n,False)
                if not 1<d<n: raise ValueError("bad divisor")
                e,rem=divmod(n,d)
                if rem or d*e!=n: raise ValueError("reconstruction")
                a,b=sorted((d,e))
                if any(a4(v>>64,v&MASK) not in (1,2) for v in (a,b)) or (a,b)!=(p,q):
                    raise ValueError("incorrect leaves")
            costs["two_complete_calls_ns"]=time.perf_counter_ns()-start
            assert sum(len(b)-1 for b in tables)==costs["mask_bytes"]
        finally:
            arm.close()
    costs["given_capture_prebuilt_oracle_to_complete_ns"]=sum(costs[k] for k in
        ("oracle_and_decompression_ns","pack_ns","load_ns","two_complete_calls_ns"))
    costs["including_instrumented_capture_and_oracle_build_ns"]=(
        costs["given_capture_prebuilt_oracle_to_complete_ns"]+costs["capture_build_observe_check_compress_ns"]+
        costs["build_grid_oracle_ns"])
    args.output.write_text(json.dumps(costs,indent=2)+"\n")


if __name__=="__main__": main()
