"""Verify geometry, then time only the matched exact quotient generation kernels."""
from collections import Counter
from hashlib import sha256
import csv
import gzip
import json
from math import gcd
from pathlib import Path
from statistics import median
import subprocess
import sys

HERE=Path(__file__).resolve().parent
TRACE=HERE.parent/"reference104/wider_sign/mixed_partial_rows.tsv.gz"
BIN=Path("/private/tmp/siqs-selection-lattice-walk")
SRC=HERE/"lattice_walk.rs"

def fixtures():
    seen=set()
    examples=[]
    with gzip.open(TRACE,"rt") as f:
        for row in csv.DictReader(f,delimiter="\t"):
            n,k,r=int(row["n_hex"],16),int(row["k"]),int(row["residual"])
            key=(n,k,r)
            if row["bits"]!="96" or k<1 or r<=1 or key in seen:continue
            seen.add(key)
            if row["residual_factors"]!=f"{r}:1" or gcd(r,2*n*k)!=1:continue
            u=int(row["raw_u"])%r
            assert (u*u-n*k)%r==0
            examples.append((n*k,r,u))
    return examples

def send(rows,m,repeat):
    data="".join(f"{d} {r} {u}\n" for d,r,u in rows)
    res=subprocess.run([str(BIN),m,str(repeat)],input=data,text=True,capture_output=True,check=True)
    mode,np,cs,t=res.stdout.split()
    assert mode==m
    return dict(mode=mode,points=int(np),checksum=int(cs),ns=int(t))

def digest(p):return sha256(p.read_bytes()).hexdigest()
def main(action):
    rows=fixtures()
    command=["rustc","--edition=2021","-C","opt-level=3","-C","target-cpu=generic","-C","no-vectorize-loops",
             "-C","no-vectorize-slp",str(SRC),"-o",str(BIN)]
    path=HERE/"lattice_walk_check.json"
    if action=="check":
        subprocess.run(command,check=True)
        edges=[(d,r,u) for d in range(1,64) for r in range(2,30) for u in range(r) if (u*u-d)%r==0]
        receipts=[]
        for cohort in (rows,edges):
            v=send(cohort,"verify",1)
            assert v["points"]==16*len(cohort)
            receipts.append(dict(anchors=len(cohort),points=v["points"],checksum=v["checksum"]))
        result=dict(sha256={str(p):digest(p) for p in (SRC,TRACE,Path(__file__),BIN)},command=command,
                    stream_counts=dict(Counter(d for d,r,u in rows)),archive_and_edge=receipts)
        path.write_text(json.dumps(result,indent=2)+"\n")
        print(receipts)
        return
    assert action=="time"
    pin=json.loads(path.read_text())
    assert all(digest(Path(p))==h for p,h in pin["sha256"].items())
    repeat=128
    samples=[]
    for rep in range(8):
        order=("direct","walk") if rep%2==0 else ("walk","direct")
        pair=[send(rows,m,repeat) for m in order]
        assert pair[0]["points"]==pair[1]["points"] and pair[0]["checksum"]==pair[1]["checksum"]
        assert all(r["points"]==16*len(rows)*repeat for r in pair)
        samples.extend(dict(block=rep,slot=slot,**r) for slot,r in enumerate(pair))
    out=HERE/"lattice_walk_times.tsv"
    with out.open("w") as f:
        writer=csv.DictWriter(f,fieldnames=samples[0].keys(),delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(samples)
    print({m:median(r["ns"]/r["points"] for r in samples if r["mode"]==m) for m in ("direct","walk")})

if __name__=="__main__": main(sys.argv[1])
