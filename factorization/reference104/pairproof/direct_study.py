"""Compare complete native exact outputs to externally verified TIFA on the same products."""
import argparse
import json
import os
import random
from pathlib import Path
from study import HERE, WIDTHS, read, run_block, sha, write

ARMS=(("flint","native"),("pari","native"),("retained1","pari_guard"),("retained1","candidate"),
      ("retained1","flint"),("retained2","pari_guard"),("switch","pari_guard"))


def measure(a):
    rows=[]
    inputs=read(a.out/"inputs.tsv")
    for rep in range(4):
        for w in WIDTHS:
            sample=[r for r in inputs if int(r["bits"])==w and r["panel"]!="warm"]
            warm=[r for r in inputs if int(r["bits"])==w and r["panel"]=="warm"]
            cases=warm+random.Random(781267+w+rep).sample(sample,len(sample))
            env=dict(os.environ,PAIRPROOF_LIB=str(a.candidate),PAIRPROOF_REFERENCES=str(a.ref),
                     TIFA_TUNING_DIR=str(a.grid.parent if w==96 else a.out/"empty"),OMP_NUM_THREADS="1")
            for j in range(len(ARMS)):
                engine,proof=ARMS[(j+rep+WIDTHS.index(w))%len(ARMS)]
                direct=proof=="native"
                cmd=[a.direct,engine] if direct else [a.solver,proof]
                data="".join(("" if direct else engine+" ")+r["n_hex"]+"\n" for r in cases)
                lines,_=run_block(cmd,data,env)
                for r,line in zip(cases,lines,strict=True):
                    label,n,p,q,ns,cpu=line.split()
                    assert (label,n,p,q)==(engine,r["n_hex"],r["p_hex"],r["q_hex"])
                    assert int(ns)>0 and int(cpu)>=0
                    if r["panel"]!="warm":
                        rows.append(dict(rep=rep,panel=r["panel"],bits=w,shape=r["shape"],engine=engine,
                                         proof=proof,n_hex=n,p_hex=p,q_hex=q,wall_ns=ns,cpu_ns=cpu))
    write(a.out/"direct-calls.tsv.gz",rows[0].keys(),rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","measure"))
    for name in ("out","direct","solver","candidate","ref","grid"):
        parser.add_argument(name,type=lambda s:Path(s).resolve())
    a=parser.parse_args()
    meta=dict(arms=ARMS,reps=4,hashes={str(p):sha(p) for p in
              (a.out/"inputs.tsv",a.direct,a.solver,a.candidate,Path(__file__),HERE/"study.py",a.grid)})
    saved=a.out/"direct-freeze.json"
    if a.action=="freeze": saved.write_text(json.dumps(meta,indent=2)+"\n")
    else:
        assert json.loads(saved.read_text())==json.loads(json.dumps(meta))
        measure(a)
