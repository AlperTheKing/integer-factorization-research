"""Frozen follow-up on separate labelled products, including two existing controls."""
import argparse
import csv
import gzip
from hashlib import sha256
from pathlib import Path
import random
import shutil
import subprocess
import time
import ctypes as c
from run import Solver, bind, MASK, COUNTS

HERE = Path(__file__).resolve().parent
SOURCE_HASH = "ce51ed51f7675de755d9bd48952fa40f1c81b2c80da5251acee6d3d3edbc1c8b"
HEADER_HASH = "c961da9eb5388c5b49c80f01ebb80301bc3512180b1b3424d65dd4129063f04d"
WILLIAMS = [(0,1,3,2), (1,2,0,3), (2,3,1,0), (3,0,2,1)]


def generate():
    from panel import prime

    rng = random.Random(0xb89af091f255e6)
    with (HERE/"gate_inputs.tsv").open("w") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["bits","idx","n","p","q"])
        for bits in (130,160,200):
            i = 0
            while i < 8:
                p,q = sorted(prime(rng,bits//2) for _ in range(2))
                if p==q or (p*q).bit_length()!=bits: continue
                w.writerow([bits,i,p*q,p,q])
                i+=1


def build(src, output):
    engine, header = src/"vo_siqs208.c",src/"vo_siqs208.h"
    if sha256(engine.read_bytes()).hexdigest()!=SOURCE_HASH or sha256(header.read_bytes()).hexdigest()!=HEADER_HASH:
        raise ValueError("unrecognised VO input")
    output.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(header,output/header.name)
    text = engine.read_text()
    guard = "if (Q > 1 && approx_log1_u128(Q) - S_sieved > max_cof_log15) continue;"
    if text.count(guard)!=1: raise ValueError("guard changed")
    bypass = output/"disable_one_guard.c"
    bypass.write_text(text.replace(guard,"/* Retain the candidate at this guard. */"))
    for name,engine_path in (("native",engine),("base",engine),("retain",bypass)):
        flags = [] if name=="native" else ["-fno-vectorize","-fno-slp-vectorize"]
        subprocess.run(["clang","-dynamiclib","-O3","-DNDEBUG",*flags,str(engine_path),
                        "-lm","-o",str(output/(name+".dylib"))],check=True)


def measure(folder, msiqs, a4path):
    with (HERE/"gate_inputs.tsv").open() as f:
        labels=[tuple(map(int,r)) for r in list(csv.reader(f,delimiter="\t"))[1:]]
    if len(labels)!=24 or len(set(r[2] for r in labels))!=24: raise ValueError("manifest")
    arms=[Solver(name,msiqs if name=="msiqs" else folder/(name+".dylib"))
          for name in ("base","retain","native","msiqs")]
    a4 = bind(c.CDLL(str(a4path.resolve())), "a4pair_verdict", [c.c_uint64,c.c_uint64],c.c_int)
    try:
        with (HERE/"gate_work.tsv").open("w") as f:
            w=csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow(["bits","idx","arm",*COUNTS])
            for bits,i,n,p,q in labels:
                for arm in arms:
                    a,s=arm.factor(n,True)
                    if a not in (p,q) or n!=p*q: raise ValueError((arm.name,n,a))
                    if s is not None: w.writerow([bits,i,arm.name,*(getattr(s,k) for k in COUNTS)])
        with gzip.open(HERE/"gate_times.tsv.gz","wt",newline="") as f:
            w=csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow(["bits","idx","rep","slot","arm","n","p","q","a4_p","a4_q","extraction_ns","complete_ns"])
            for rep in range(4):
                idxs=list(range(len(labels)))
                random.Random(91274+rep).shuffle(idxs)
                for j in idxs:
                    bits,i,n,p,q=labels[j]
                    for slot,idx in enumerate(WILLIAMS[(j+rep)%4]):
                        arm=arms[idx]
                        t0=time.perf_counter_ns()
                        a,_=arm.factor(n,False)
                        t1=time.perf_counter_ns()
                        if not 1<a<n: raise ValueError((n,a))
                        b,r=divmod(n,a)
                        if r or a*b!=n: raise ValueError("bad reconstruction")
                        a,b=sorted((a,b))
                        if b.bit_length()>128: raise ValueError("bridge capacity")
                        va,vb=a4(a>>64,a&MASK),a4(b>>64,b&MASK)
                        if va not in (1,2) or vb not in (1,2): raise ValueError((va,vb))
                        t2=time.perf_counter_ns()
                        if (a,b)!=(p,q): raise ValueError("label mismatch")
                        w.writerow([bits,i,rep,slot,arm.name,n,a,b,va,vb,t1-t0,t2-t0])
                f.flush()
                print(f"finished gate panel pass {rep+1}/4",flush=True)
    finally:
        for arm in arms: arm.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    commands=parser.add_subparsers(dest="command",required=True)
    commands.add_parser("generate")
    prep=commands.add_parser("build")
    prep.add_argument("source",type=Path)
    prep.add_argument("output",type=Path)
    run=commands.add_parser("measure")
    for name in ("build","msiqs","a4"): run.add_argument(name,type=Path)
    args=parser.parse_args()
    if args.command=="generate": generate()
    elif args.command=="build": build(args.source,args.output)
    else: measure(args.build,args.msiqs,args.a4)
