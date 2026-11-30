"""Charge small-factor extraction once and compare independent cofactor tests."""
import argparse
import json
import os
import random
from pathlib import Path
from wide_study import BITS
from study import HERE, read, run_block, sha, write

ARMS = ("a4","sqft128","gmp_mr128","openssl")
SIZES = {512:16,1024:16,2048:16,4096:8,8192:6}


def measure(a):
    cases=read(a.out/"wide-inputs.tsv")
    rows, rss=[], []
    for bits in BITS:
        group=[r for r in cases if int(r["bits"])==bits]
        warm, items=group[0],group[1:1+SIZES[bits]]
        assert len(items)==SIZES[bits]
        for rep in range(3):
            batch=[warm,*random.Random(836093+rep+bits).sample(items,len(items))]
            for slot in range(len(ARMS)):
                proof=ARMS[(slot+rep+BITS.index(bits))%len(ARMS)]
                lines, peak=run_block([a.runner,proof], "".join(r["n_hex"]+"\n" for r in batch),
                                     dict(os.environ,A4PAIR_LIB=str(a.a4),OMP_NUM_THREADS="1"))
                for r,line in zip(batch,lines,strict=True):
                    tag,n,p,q,ns,cpu,ps,qs=line.split()
                    assert (tag,n,p,q)==(proof,r["n_hex"],r["p_hex"],r["q_hex"])
                    assert ps=="1" and qs in ("1","2") and min(int(ns),int(cpu))>0
                    if int(r["idx"])>=0:
                        rows.append(dict(bits=bits,idx=r["idx"],proof=proof,rep=rep,n_hex=n,
                                         p_hex=p,q_hex=q,p_status=ps,q_status=qs,wall_ns=ns,cpu_ns=cpu))
                rss.append(dict(bits=bits,rep=rep,slot=slot,proof=proof,peak_bytes=peak))
    write(a.out/"reuse-calls.tsv.gz",rows[0].keys(),rows)
    write(a.out/"reuse-rss.tsv",rss[0].keys(),rss)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","measure"))
    for name in ("out","runner","a4"):
        parser.add_argument(name,type=lambda s:Path(s).resolve())
    args=parser.parse_args()
    manifest=args.out/"reuse-freeze.json"
    pinned=[args.out/"wide-inputs.tsv",args.runner,args.a4,Path(__file__),HERE/"study.py",
            args.runner.parent/"reuse-build.json"]
    settings=dict(hashes={str(p):sha(p) for p in pinned},sample=SIZES,arms=ARMS,reps=3,
                  inference="paired cofactor-width comparisons; OpenSSL changes to 128 rounds above 2048 bits")
    if args.action=="freeze": manifest.write_text(json.dumps(settings,indent=2)+"\n")
    else:
        assert json.loads(manifest.read_text())==json.loads(json.dumps(settings))
        measure(args)
