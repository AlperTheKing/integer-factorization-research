"""Measure a complete service's process high-water memory in one fresh process per method."""
import argparse
import csv
import json
from pathlib import Path
import resource
import subprocess
import sys

sys.dont_write_bytecode=True
from compare_run import Native,Service,load_candidate,read_cases
from compare_roster import header,validate_files


def peak():
    usage=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return usage if sys.platform=="darwin" else 1024*usage


def measure(ref,manifest,kind,source,entry):
    lib=Native(ref)
    cases=read_cases(manifest,lib,False)
    baseline=peak()
    callback=clear=None
    if kind!="classical":
        callback,init,clear=load_candidate(kind,Path(source),entry)
        if init: init()
    service=Service(lib,callback)
    ready=peak()
    hits=backs=0
    try:
        for panel,ident,bits,n,p,q in cases:
            a,b,hit,back=service.run(n)
            if (a,b)!=(p,q): raise ValueError("incorrect output in memory trial")
            hits+=hit
            backs+=back
        end=peak()
    finally:
        service.close()
        if clear: clear()
    return len(cases),hits,backs,baseline,ready,end,end-baseline


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("reference",type=Path)
    ap.add_argument("manifest",type=Path)
    ap.add_argument("--candidate",nargs=4,action="append",default=[])
    mode=ap.add_mutually_exclusive_group()
    mode.add_argument("--roster",type=Path)
    mode.add_argument("--exploratory",action="store_true")
    ap.add_argument("--child",nargs=3,help=argparse.SUPPRESS)
    a=ap.parse_args()
    if a.child:
        print(json.dumps(measure(a.reference,a.manifest,*a.child)))
        return
    if a.roster:
        a.candidate,record=validate_files(a.roster,a.reference,a.candidate,"final-memory")
    elif a.exploratory:
        record={"mode":"exploratory-memory"}
    else:
        ap.error("memory comparison requires --roster or --exploratory")
    print(header(record))
    w=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    w.writerow("method inputs hits flint_calls base_bytes ready_bytes peak_bytes incremental_peak_bytes".split())
    for name,kind,source,entry in [("classical","classical","-","-"),*a.candidate]:
        cmd=[sys.executable,"-B",str(Path(__file__).resolve()),str(a.reference),str(a.manifest),"--child",kind,source,entry]
        out=subprocess.check_output(cmd,text=True)
        vals=json.loads(out)
        if len(vals)!=7 or vals[0]!=132: raise ValueError("incomplete memory observation")
        w.writerow([name,*vals])


if __name__=="__main__": main()
