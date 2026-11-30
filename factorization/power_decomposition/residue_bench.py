"""Freeze and run the matched searches on previously unseen synthetic integers."""
from pathlib import Path
import argparse
import itertools
import json
import os
import random
import subprocess
from residue_panel import HERE, SEEDS
from panel_paths import RUST, A4
from study import freeze, read_rows, save_rows, sha

DRIVER = Path("/private/tmp/factor-power-residue/driver")
LIB = Path("/private/tmp/power-decomposition/libpp_hidden.dylib")
METHODS = ("hrust","parifull","res1","res2","resimage","trial","flinttrial")
SEARCH = METHODS[2:]
ROSTER = list(itertools.product((1,2),METHODS))
ROTATIONS = 5


def pins():
    paths = [DRIVER,LIB,RUST,A4,HERE/"residue_bench.py",HERE/"residue_protocol.md",HERE/"residue_panel.py",
             *(HERE/f"{name}_inputs.tsv.gz" for name in SEEDS)]
    return dict(sha256={p.name:sha(p.read_bytes()) for p in paths},seeds=SEEDS,
                methods=METHODS,rotations=ROTATIONS,caps=[1,2])


def measure(name):
    if json.loads((HERE/"residue_pins.json").read_text())!=json.loads(json.dumps(pins())):
        raise ValueError("input, policy or binary changed")
    cases = read_rows(HERE/f"{name}_inputs.tsv.gz")
    blocks,calls = [],[]
    for rotation in range(ROTATIONS):
        rng = random.Random(f"power-witness-run/{SEEDS[name]}/{rotation}")
        warm, formal = ([r for r in cases if r["role"]==v] for v in ("warm","formal"))
        rng.shuffle(warm)
        rng.shuffle(formal)
        order = warm+formal
        input_stream="".join(r["n_hex"]+"\n" for r in order)
        roster=ROSTER[:]
        rng.shuffle(roster)
        for index,(cap,method) in enumerate(roster):
            result=subprocess.run([str(DRIVER),method,str(cap),str(RUST),str(A4)],input=input_stream,text=True,
                capture_output=True,env={**os.environ,"RESIDUE_LIB":str(LIB)},timeout=240)
            if result.returncode:
                raise ValueError(f"{method}/{cap}: {result.stderr}, {result.stdout[-500:]}")
            first,*rows,last=result.stdout.splitlines()
            tag,setup,initial_rss=first.split("\t")
            last_tag,peak=last.split("\t")
            assert (tag,last_tag,len(rows))==("setup","rss",len(cases))
            blocks.append(dict(rotation=rotation,order=index,cap=cap,method=method,setup_ns=setup,
                               initial_rss=initial_rss,peak_rss=peak))
            for line,c in zip(rows,order,strict=True):
                (tag,wall,cpu,stage,factor,a4,e,nchecks,vector,attempt,divisor,search,pieces)=line.split("\t")
                assert tag=="row" and int(wall)>0 and c["factors"]==vector,(method,c["id"],line)
                assert int(nchecks)==len(vector.split(","))
                assert int(e)==(1 if method=="parifull" else int(c["max_exponent"]))
                eligible=int(c["bits"])>=192 and int(c["max_exponent"])==1
                assert int(attempt)==int(eligible and method in SEARCH),(method,c["id"],attempt,eligible)
                d=int(divisor,16)
                if d:
                    n=int(c["n_hex"],16)
                    assert int(attempt) and 1<d<n and n%d==0 and int(pieces)>0
                else:
                    assert int(pieces)==0
                calls.append(dict(id=c["id"],role=c["role"],cap=cap,method=method,rotation=rotation,
                    wall_ns=wall,cpu_ns=cpu,stage_ns=stage,factor_ns=factor,a4_ns=a4,
                    exponent=e,calls=nchecks,output_sha256=sha(vector.encode()),attempt=attempt,
                    divisor_hex=divisor,search_ns=search,pieces=pieces))
        save_rows(HERE/f"{name}_blocks.tsv",blocks)
        save_rows(HERE/f"{name}_calls.tsv.gz",calls)
        print(name,"rotation",rotation+1,"/",ROTATIONS,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze",*SEEDS))
    action=parser.parse_args().action
    if action=="freeze":
        freeze(HERE/"residue_pins.json",pins())
    else:
        measure(action)
