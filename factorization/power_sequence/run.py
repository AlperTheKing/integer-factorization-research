"""Run a fixed roster, checking every full output and bounded probe."""
import argparse
import json
import os
from pathlib import Path
import random
import subprocess
from panels import HERE, PREVIOUS, SEEDS, read_rows, save_rows
from residue_bench import DRIVER, RUST, A4, LIB as IMAGE
from classical_build import LIB as BRENT
from study import freeze, sha

COMBINED=Path("/private/tmp/factor-power-sequence/libsequence.dylib")
ARMS={"image":("resimage",IMAGE),"brent":("res1",BRENT),
      "hybrid":("res1",COMBINED),"reverse":("res2",COMBINED),
      "tree":("trial",IMAGE),"pari":("parifull",IMAGE)}
CAPS=(1,2)
ROTATIONS=3


def manifest(files,arms,caps,rotations):
    return dict(hashes={str(p.name):sha(p.read_bytes()) for p in files},
                arms=list(arms),caps=list(caps),rotations=rotations)


def measure(name,seed,arms,caps,rotations,inputs,output,tag):
    calls,blocks=[],[]
    for rot in range(rotations):
        rng=random.Random(f"arithmetic-sequence/{tag}/{seed}/{rot}")
        warm,formal=([c for c in inputs if c["role"]==kind] for kind in ("warm","formal"))
        rng.shuffle(warm)
        rng.shuffle(formal)
        stream=warm+formal
        stdin="".join(c["n_hex"]+"\n" for c in stream)
        order=[(m,cap) for m in arms for cap in caps]
        rng.shuffle(order)
        for index,(m,cap) in enumerate(order):
            token,lib=arms[m]
            rng_seed=seed+rot*5689
            env={**os.environ,"RESIDUE_LIB":str(lib),"PROBE_ROTATION_SEED":str(rng_seed),
                 "SEQUENCE_IMAGE_LIB":str(IMAGE),"SEQUENCE_BRENT_LIB":str(BRENT)}
            proc=subprocess.run([str(DRIVER),token,str(cap),str(RUST),str(A4)],input=stdin,text=True,
                                capture_output=True,env=env,timeout=300)
            if proc.returncode:
                raise RuntimeError((name,m,cap,rot,proc.returncode,proc.stderr,proc.stdout[-500:]))
            setup,*rows,rss=proc.stdout.splitlines()
            st,ns,initial=setup.split("\t");rt,peak=rss.split("\t")
            assert (st,rt,len(rows))==("setup","rss",len(stream))
            blocks.append(dict(rotation=rot,order=index,method=m,cap=cap,setup_ns=ns,initial_rss=initial,
                               peak_rss=peak,brent_seed=rng_seed))
            for line,c in zip(rows,stream,strict=True):
                (row,wall,cpu,stage,factor,a4,exponent,checks,vector,
                 attempt,divisor,search,pieces)=line.split("\t")
                assert row=="row" and vector==c["factors"] and int(wall)>0,(name,c["id"],m,line)
                assert int(checks)==len(vector.split(","))
                assert int(exponent)==(1 if m=="pari" else int(c["max_exponent"]))
                assert int(attempt)==int(m!="pari" and int(c["bits"])>=192 and int(c["max_exponent"])==1)
                n,d=int(c["n_hex"],16),int(divisor,16)
                assert (not d or (1<d<n and n%d==0)) and bool(int(pieces))==bool(d)
                calls.append(dict(id=c["id"],role=c["role"],method=m,cap=cap,rotation=rot,wall_ns=wall,
                    cpu_ns=cpu,stage_ns=stage,factor_ns=factor,a4_ns=a4,calls=checks,output_sha256=sha(vector.encode()),
                    exponent=exponent,attempt=attempt,divisor_hex=divisor,search_ns=search,pieces=pieces))
        save_rows(output/f"{name}_calls.tsv.gz",calls)
        save_rows(output/f"{name}_blocks.tsv",blocks)
        print(name,rot+1,"/",rotations,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze",*SEEDS))
    a=parser.parse_args().action
    files=[DRIVER,RUST,A4,IMAGE,BRENT,COMBINED,HERE/"panels.py",HERE/"run.py",HERE/"protocol.md",
           *(HERE/f"{name}_inputs.tsv.gz" for name in SEEDS)]
    cfg=manifest(files,ARMS,CAPS,ROTATIONS)
    if a=="freeze":
        freeze(HERE/"pins.json",cfg)
    else:
        assert json.loads((HERE/"pins.json").read_text())==cfg
        measure(a,SEEDS[a],ARMS,CAPS,ROTATIONS,read_rows(HERE/f"{a}_inputs.tsv.gz"),HERE,"first")


if __name__=="__main__":
    main()
