"""Price H=4 auxiliary screens through the known first split against entire native solves."""
from collections import defaultdict
from hashlib import sha256
from itertools import groupby
import json
from math import gcd,prod
import os
from pathlib import Path
from statistics import median
import subprocess
import sys

from norm_online import HERE,GRID,ARCH,archived_streams,candidate_points,configured_base,is_prime
from challenge_panel import read_rows,save_rows

BIN=Path("/private/tmp/siqs-screen-cost")
RUNNER=Path("/private/tmp/order-geometry-engine/runner")
REF=Path("/private/tmp/qs-widersign/balanced/m1")
A4=Path("/private/tmp/pairproof-a4-01/liba4pair.dylib")
GRIDDIR=Path("/private/tmp/tifa104-tune-study/trained/grid")
LABELS=HERE.parent/"reference104/dyadic_family/signed_inputs.tsv"
PIN=HERE/"screen_cost_pins.json"
REPEAT=8
MODES=("native","reciprocal","gmp")

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def materialize():
    final={a["n_hex"]:a["modes"]["4"]["through_first"] for a in
           json.loads((HERE/"norm_online.json").read_text())["streams"] if a["k"]>0}
    labels={a["n_hex"]:a for a in read_rows(LABELS)}
    group={}
    for (n,k),rows in archived_streams():
        if k<=0:continue
        name=f"{n:x}"
        limit=final[name]
        seen=set()
        batches=[]
        for position,block in groupby(rows,lambda r:int(r["positions"])):
            if position>limit["position"]:break
            batch=[]
            for row in block:
                r=int(row["residual"])
                if r in seen or r<=1:continue
                seen.add(r)
                if not is_prime(r) or gcd(r,2*n*k)!=1:continue
                u=int(row["raw_u"])
                batch.extend(abs(q) for x,y,q in candidate_points(n*k,u,r,4))
            if batch:batches.append(batch)
        assert sum(map(len,batches))==limit["tested"]
        base=configured_base(n,k)
        data="".join(" ".join(map(str,line))+"\n" for line in [base,*batches])
        powers=prod(p**(64//(p.bit_length()-1)) for p in base)
        hits=sum(v>0 and powers%v==0 for batch in batches for v in batch)
        group[name]=(labels[name],data,hits)
    assert len(group)==8
    return group

def invoke(exe,args,data,env=None):
    return subprocess.run([str(exe),*args],input=data,text=True,capture_output=True,env=env,
                          check=True,timeout=30).stdout.splitlines()

def native(label,rep):
    # This unchanged native runner returns its internal parsed-input-to-A4-checked-output wall.
    env=dict(os.environ,OMP_NUM_THREADS="1",TIFA_TUNING_DIR=str(GRIDDIR),
             PAIRPROOF_REFERENCES=str(REF),A4PAIR_LIB=str(A4))
    n=label["n_hex"]
    result=invoke(RUNNER,["retained1"],(n+"\n")*(rep+1),env)
    assert len(result)==rep+1
    walls=[]
    for line in result:
        mode,hn,p,q,wall,cpu,winner,hit=line.split()
        assert hn==n and (p,q)==(label["p_hex"],label["q_hex"]) and mode==winner=="retained1" and hit=="0"
        assert int(p,16)*int(q,16)==int(n,16)
        walls.append(int(wall))
    return sum(walls[1:])/rep

def measure(mode,g,rep):
    label,data,hits=g
    if mode=="native":return native(label,rep)
    line,=invoke(BIN,[mode,str(rep)],data)
    actual,wall=map(int,line.split())
    assert actual==hits*rep,(actual,hits,rep)
    return wall/rep

def main(action):
    group=materialize()
    files=[Path(__file__),HERE/"screen_cost.rs",HERE/"norm_batch.rs",HERE/"norm_online.json",
           HERE/"norm_pairs.py",HERE/"norm_online.py",HERE/"screen_protocol.md",ARCH,LABELS,GRID,GRIDDIR/"siqs.tuning",
           RUNNER,REF/"retained.dylib",A4,BIN]
    if action=="check":
        cmd=["rustc","--edition=2021","-C","opt-level=3","-C","target-cpu=generic","-C","no-vectorize-loops",
             "-C","no-vectorize-slp","-L","native=/opt/homebrew/opt/gmp/lib",str(HERE/"screen_cost.rs"),"-o",str(BIN)]
        subprocess.run(cmd,check=True)
        for v in group.values():
            measure("verify",v,1)
            measure("native",v,1)
        pin=dict(command=cmd,sha256={str(p):digest(p) for p in files},
                 fixture={n:sha256(data.encode()).hexdigest() for n,(_,data,_) in group.items()},repeats=REPEAT)
        PIN.write_text(json.dumps(pin,indent=2)+"\n")
        print("matched eight H4 verdict streams and native solver outputs");return
    assert action=="time"
    pin=json.loads(PIN.read_text())
    assert {str(p):digest(p) for p in files}==pin["sha256"]
    rows=[]
    for block in range(6):
        for i,(name,g) in enumerate(sorted(group.items())):
            offset=(block//2+i)%3
            order=MODES[offset:]+MODES[:offset]
            for slot,m in enumerate(order[::(-1 if block%2 else 1)]):
                rows.append(dict(block=block,slot=slot,n_hex=name,mode=m,ns=measure(m,g,REPEAT)))
    save_rows(HERE/"screen_cost_times.tsv",rows)
    for m in MODES:
        total=sum(median(r["ns"] for r in rows if r["mode"]==m and r["n_hex"]==n) for n in group)
        print(m,total/1e6,"ms over 8 integers")

if __name__=="__main__": main(sys.argv[1])
