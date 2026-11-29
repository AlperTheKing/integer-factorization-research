"""Reconcile the scalar relation collector with the exact offline factor-producing prefixes."""
import argparse
import csv
import io
import subprocess
import sys
from pathlib import Path
sys.dont_write_bytecode=True
from fusion import native_bases, trace_cases


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for x in ("trace","offline","driver"): parser.add_argument(x,type=Path)
    args=parser.parse_args()
    bases=native_bases(args.trace)
    with args.offline.open() as f:
        targets={(int(r["n_hex"],16),r["family"],int(r["cf_steps"])):r for r in csv.DictReader(f,delimiter="\t")}
    parts=[]
    with args.trace.open() as f:
        for n,attempts in trace_cases(f):
            at,=attempts
            primes,=bases[n]
            index={p:j for j,p in enumerate(primes)}
            rows=[r for r in at.rows if r.accepted]
            k,={(r.y*r.y-r.value)//n for r in rows}
            parts.extend((f"{n:x} {k} {len(primes)} {len(rows)}\n"," ".join(map(str,primes))+"\n"))
            for row in rows:
                ix=[index[p] for p,e in row.base if p>0 for _ in range(e)]
                parts.append(f"{row.poly} {row.survivors} {row.y:x} {int(row.value<0)} {row.rest} {len(ix)} "
                             +" ".join(map(str,ix))+"\n")
    run=subprocess.run([args.driver.resolve(),"replay"],input="".join(parts),text=True,
                       capture_output=True,check=True)
    seen=set()
    for row in csv.DictReader(io.StringIO(run.stdout),delimiter="\t"):
        n=int(row["n_hex"],16)
        key=n,row["family"],int(row["cap"])
        if key in seen: raise ValueError("duplicate replay")
        seen.add(key)
        r=targets[key]
        actual=(row["source"],int(row["poly"]),int(row["survivors"]),int(row["seed_steps"]))
        expected=(r["source"],int(r["first_polynomial"]),int(r["first_survivors"]),int(r["cf_steps_used"]))
        d=int(row["divisor_hex"],16); ref=int(r["factor_hex"],16)
        if actual!=expected or n%ref or d not in (ref,n//ref): raise ValueError((key,actual,expected,d,ref))
        if row["source"]=="sieve" and int(row["seed_rows"])!=int(r["eligible_cf_rows"]):
            raise ValueError("emitted row count differs at exhaustion")
    if seen!=set(targets): raise ValueError("missing expected case")
    print(f"# {len(seen)} configurations on {len(bases)} inputs fully agreed, including first polynomial and sieve survivor total.")
    print(run.stdout,end="")

if __name__=="__main__": main()
