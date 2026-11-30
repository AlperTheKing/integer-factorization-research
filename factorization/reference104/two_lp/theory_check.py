"""Independent small exhaustive and seeded fixtures for the actual GMP engine."""
from collections import Counter
import csv
import io
import json
from math import isqrt
from pathlib import Path
from random import Random
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent


def check():
    primes=[p for p in range(102,701) if all(p%i for i in range(2,isqrt(p)+1))]
    p,l,limit=101,500,50500
    streams={}
    for j in range(3):
        rng=Random(19011+j)
        singles=[q for q in primes if q<=l]
        draws=[(1,1),(1,107),(1,109),(103,103)]
        draws.extend([(1,12289),(1,32749),(1,40961)]*16)
        draws.extend((a,b) for a in primes[:20] for b in primes if a<=b)
        draws.extend((1,rng.choice(singles)) for _ in range(256))
        rng.shuffle(draws)
        streams[f"{101*103+j:x}"]=draws
    with tempfile.TemporaryDirectory() as tmp:
        graph=Path(tmp)/"graph";batch=Path(tmp)/"batch"
        subprocess.run(["rustc","--edition=2021","-C","opt-level=1",HERE/"theory_graph.rs","-o",graph],check=True)
        subprocess.run(["rustc","--edition=2021","-C","opt-level=1","-L","native=/opt/homebrew/opt/gmp/lib",
                        HERE/"theory_batch.rs","-o",batch],check=True)
        subprocess.run([graph,"--check"],check=True)
        plain="".join(f"{n}\t{i}\t{p}\t{l}\t{limit}\t{a*b:x}\n" for n,stream in streams.items()
                      for i,(a,b) in enumerate(stream,1))
        runs=[]
        for block in (1,17,512):
            result=subprocess.run([batch,str(block)],input=plain,text=True,capture_output=True,check=True)
            actual={(r["n_hex"],int(r["seq"])):(int(r["lp1"]),int(r["lp2"]),int(r["released_at"]))
                    for r in csv.DictReader(io.StringIO(result.stdout),delimiter="\t")}
            expected={}
            for n,stream in streams.items():
                anchors={}
                for idx,(a,b) in enumerate(stream):
                    if a==1 and 1<b<=l: anchors.setdefault(b,idx//block)
                    visible=min(anchors.get(a,10**8),anchors.get(b,10**8))<idx//block
                    if a*b<=limit and b<=l and (a==1 or a==b or visible):
                        end=min((idx//block+1)*block,len(stream))
                        expected[n,idx+1]=a,b,end
            assert actual==expected
            totals=Counter()
            for r in csv.DictReader(io.StringIO(result.stderr),delimiter="\t"):
                totals.update({k:int(r[k]) for k in ("rows","unresolved_queries","gcd_one","proper",
                                                     "saturated","invalid_partner","square_edges")})
            assert all(totals[k]>0 for k in ("proper","saturated","gcd_one","square_edges"))
            runs.append(dict(block=block,found=len(actual),**totals))
    (HERE/"theory_check.json").write_text(json.dumps(runs,indent=2)+"\n")
    return runs


if __name__=="__main__":
    print(check())
