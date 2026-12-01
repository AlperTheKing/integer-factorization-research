"""Capture and independently audit the two exact relation streams on the new panel."""
import argparse
import csv
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

from build import HERE, PANEL, WORKERS, source_check
module_spec=importlib.util.spec_from_file_location("holdout_schedule", HERE/"measure.py")
schedule=importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(schedule)
from confirm import A4, parse

sys.path.insert(0,str(WORKERS/"equivalence"))
from verify import audit


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace",type=Path)
    parser.add_argument("--check-only",action="store_true")
    args=parser.parse_args()
    with PANEL.open() as f:
        panel=list(csv.DictReader(f,delimiter="\t"))
    trace=args.trace.resolve()
    hashes=json.loads((HERE/"build.json").read_text())["outputs"]
    if not args.check_only:
        runner,dirs,_=schedule.mounts()
        for cap,subdir in ((1,"stock-audit"),(2,"audit")):
            target=trace/str(cap)
            target.mkdir(parents=True,exist_ok=True)
            lib=dirs["native_q8"].parent/subdir
            source_check(lib/"retained.dylib",hashes[subdir])
            env=dict(os.environ,VO_CHECK_DIR=str(target),PAIRPROOF_REFERENCES=str(lib),A4PAIR_LIB=str(A4),
                     OMP_NUM_THREADS="1")
            for idx,row in enumerate(panel):
                run=subprocess.run([runner,f"retained{cap}"],env=env,input=row["n_hex"]+"\n",
                                   text=True,capture_output=True,timeout=45,check=True)
                spec=dict(repeat=0,bits=int(row["bits"]),workers=cap,arm=subdir)
                good,bad=parse(spec,[row],run.stdout.splitlines())
                assert not run.stderr and not bad and len(good)==1,(idx,cap,run.stderr,bad)
            mode="serial" if cap==1 else "coop"
            for idx in range(len(panel)):
                for suffix in (".tsv","-base.tsv"):
                    name=f"{idx:02d}-{mode}{suffix}"
                    (target/name).replace(trace/name)
    rows=[]
    for idx,label in enumerate(panel):
        result=audit(idx,label,trace)
        counts=[]
        for role in (0,1,2):
            part=trace/("1" if role==0 else "2")
            with (part/f"{idx:02d}-role{role}-work.tsv").open() as f:
                x,=csv.DictReader(f,delimiter="\t")
            counts.append(int(x["polys"]))
        serial,caller,helper=counts
        family=result["stop_family"]
        r=1+result["stop_poly"]
        # Count actual visits. Selected family indices can have gaps in principle.
        bound=128+(128-r if family%2 else 0)
        extra=caller+helper-serial
        assert result["trailing_rows"]==0 and 0<=extra<=bound
        result.update(serial_polys=serial,caller_polys=caller,helper_polys=helper,extra=extra,bound=bound)
        rows.append(result)
    with (HERE/"endpoints.tsv").open("w") as f:
        writer=csv.DictWriter(f,rows[0],delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("Verified",len(rows),"first productive rows and",sum(x["rows"] for x in rows),"signed relations")


if __name__=="__main__":
    main()
