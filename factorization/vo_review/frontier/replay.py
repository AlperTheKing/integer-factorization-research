"""Finite timing control. The two traces come from the published labelled panel."""
import argparse
import csv
import ctypes as c
import hashlib
from pathlib import Path
import resource
import shutil
import struct
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"measure"))
from run import MASK, Solver, bind
from rank import read_tsv

ARM_NAMES = ("base","paint","prepaid","msiqs")
SOURCE = "ce51ed51f7675de755d9bd48952fa40f1c81b2c80da5251acee6d3d3edbc1c8b"
HEADER = "c961da9eb5388c5b49c80f01ebb80301bc3512180b1b3424d65dd4129063f04d"
POLY = struct.Struct("<6Q2I")
HIT = struct.Struct("<HBB")
DESCRIPTOR = struct.Struct("<4Q2I")
WILLIAMS = [(0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1)]


def labels(panel="primary"):
    allowed = (0,1) if panel=="primary" else (2,3,4,5,6,7)
    return {int(r["idx"]):tuple(int(r[k]) for k in ("n","p","q"))
            for r in read_tsv(HERE.parent/"measure/gate_inputs.tsv")
            if r["bits"]=="130" and int(r["idx"]) in allowed}


def to_words(x, count):
    return [(x>>(64*i)) & MASK for i in range(count)]


def pack(polys, bases, eligible, directory, panel="primary"):
    directory.mkdir(parents=True,exist_ok=True)
    started = time.perf_counter_ns()
    weights = {(int(r["idx"]),int(r["p"])):(int(r["index"]),int(r["weight"]))
               for r in read_tsv(bases)}
    by_poly = {}
    for r in read_tsv(eligible):
        key = int(r["idx"]),int(r["ordinal"])
        by_poly.setdefault(key,[]).append(r)
    refs = labels(panel)
    packed = {i:(bytearray(),bytearray()) for i in refs}
    prior = {}
    for r in read_tsv(polys):
        idx,ordinal = int(r["idx"]),int(r["ordinal"])
        if idx not in packed or int(r["n"]) != refs[idx][0]:
            raise ValueError("unsupported input")
        if idx not in prior and ordinal!=0: raise ValueError("missing initial polynomial")
        if idx in prior and ordinal != prior[idx]+1: raise ValueError("incomplete stream")
        prior[idx] = ordinal
        descriptors,hits = packed[idx]
        a,b,c0 = (int(r[v]) for v in ("a","b","c"))
        rows = by_poly.pop((idx,ordinal),[])
        if len(rows)>255: raise ValueError("input exceeds the original candidate buffer")
        descriptors.extend(POLY.pack(*to_words(a,2),*to_words(b,2),*to_words(c0,2),
                                     len(hits)//HIT.size,len(rows)))
        for row in rows:
            factors = [int(x.split("^")[0]) for x in row["exponents"].split(",") if x]
            score = sum(weights[idx,p][1] for p in factors
                        if weights[idx,p][0] >= int(r["sieve_start"]) and a%p != 0)
            hits.extend(HIT.pack(int(row["pos"]),int(row["raw"]),score))
    if by_poly: raise ValueError("unexpected rows")
    for idx,(descriptors,hits) in packed.items():
        n=refs[idx][0]
        header=DESCRIPTOR.pack(*to_words(n,4),len(descriptors)//POLY.size,len(hits)//HIT.size)
        (directory/f"{idx}.mask").write_bytes(header+descriptors+hits)
    print(f"pack_ns={time.perf_counter_ns()-started}")


def unique_replace(source,before,after):
    if source.count(before)!=1: raise ValueError("source anchor changed")
    return source.replace(before,after)


def build(source_dir, dest):
    cpath, hpath = source_dir/"vo_siqs208.c",source_dir/"vo_siqs208.h"
    if hashlib.sha256(cpath.read_bytes()).hexdigest()!=SOURCE or hashlib.sha256(hpath.read_bytes()).hexdigest()!=HEADER:
        raise ValueError("unsupported VO source")
    dest.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(hpath,dest/hpath.name)
    code=cpath.read_text()
    flags=["clang","-dynamiclib","-O3","-DNDEBUG","-fno-vectorize","-fno-slp-vectorize"]
    subprocess.run([*flags,str(cpath),"-lm","-o",str(dest/"base.dylib")],check=True)
    for mode in ("paint","prepaid"):
        text=unique_replace(code,"struct vo_ctx208 {",(HERE/"replay.inc").read_text()+"\nstruct vo_ctx208 {")
        anchor="u256 vo_siqs208_factor(vo_ctx208_t *ctx, u256 N, vo208_stats_t *stats) {"
        text=unique_replace(text,anchor,anchor+"\n    replay_begin(N);")
        begin=text.index("            init_sieve_swar208(ctx, W);")
        end=text.index("            ctx->n_poly_cands = nc;",begin)
        fill=("            init_sieve_swar208(ctx, W);\n            run_sieve_tiers208(ctx, W, q_sorted, q_cnt);\n"
              if mode=="paint" else "")
        text=text[:begin]+fill+("            int nc = replay_poly(A, B_cur, C_cur, W, ctx->cand_pos, "
                                +("ctx->sieve" if mode=="paint" else "NULL")+");\n")+text[end:]
        text=unique_replace(text,"int S_sieved = (int)ctx->sieve[pos] - (int)exact_para_at208(ctx, pos) - tile_sum;",
                            "int S_sieved = replay_scores[c];")
        text=unique_replace(text,"if (Q > 1 && approx_log1_u128(Q) - S_sieved > max_cof_log15) continue;",
                            "/* Eligibility is supplied by the offline control. */")
        path=dest/(mode+".c")
        path.write_text(text)
        subprocess.run([*flags,str(path),"-lm","-o",str(dest/(mode+".dylib"))],check=True)


def install(arm, masks, refs):
    buffers=[]
    if arm.name in ("paint","prepaid"):
        load=bind(arm.lib,"replay_load",[c.c_uint,c.c_void_p,c.c_size_t],c.c_int)
        for idx in refs:
            raw=(masks/f"{idx}.mask").read_bytes()
            buf=c.create_string_buffer(raw)
            if not load(idx,buf,len(raw)): raise ValueError("invalid mask")
            buffers.append(buf)
    return buffers


def observe(directory, masks, panel, output):
    refs=labels(panel)
    rankfile=HERE/("full_rank.tsv" if panel=="primary" else "confirmation_rank.tsv")
    expected={(int(r["idx"]),r["mode"]):int(r["first_prod_poly"])+1 for r in read_tsv(rankfile)}
    with output.open("w") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(["idx","arm","polys","candidates","full","lp1","dependencies"])
        for name in ("base","paint","prepaid"):
            arm=Solver(name,directory/(name+".dylib"))
            buffers=install(arm,masks,refs)
            try:
                for idx,(n,p,q) in refs.items():
                    divisor,s=arm.factor(n,True)
                    if divisor not in (p,q) or s.polys!=expected[idx,"stored" if name=="base" else "all"]:
                        raise ValueError(("prefix did not reproduce",idx,name))
                    w.writerow([idx,name,s.polys,s.cands,s.full_rels,s.lp1_rels,s.deps_tested])
            finally:
                arm.close()
            del buffers


def memory(directory, masks, msiqs, a4lib, mode):
    if mode not in ARM_NAMES: raise ValueError(mode)
    refs=labels()
    a4=bind(c.CDLL(str(a4lib.resolve())),"a4pair_verdict",[c.c_uint64,c.c_uint64],c.c_int)
    start=time.perf_counter_ns()
    arm=Solver(mode,msiqs if mode=="msiqs" else directory/(mode+".dylib"))
    tables=install(arm,masks,refs)
    setup=time.perf_counter_ns()-start
    try:
        for n,p,q in refs.values():
            a,_=arm.factor(n,False)
            if a not in (p,q) or n!=p*q: raise ValueError("wrong factors")
            for prime in (p,q):
                if a4(prime>>64,prime&MASK) not in (1,2): raise ValueError("A4")
        size=sum(len(buf)-1 for buf in tables)
        print(mode,setup,size,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,sep="\t")
    finally:
        arm.close()


def compare(directory, masks, msiqs, a4lib, logfile, panel="primary"):
    a4=bind(c.CDLL(str(a4lib.resolve())),"a4pair_verdict",[c.c_uint64,c.c_uint64],c.c_int)
    refs=labels(panel)
    arms={name:Solver(name,msiqs if name=="msiqs" else directory/(name+".dylib")) for name in ARM_NAMES}
    buffers=[]
    try:
        for arm in arms.values():
            buffers.extend(install(arm,masks,refs))
        for idx,(n,p,q) in refs.items():
            for name,arm in arms.items():
                f,s=arm.factor(n,True)
                if f not in (p,q): raise ValueError(("preflight",idx,name,f))
                if s: print("work",idx,name,s.polys,s.cands,s.full_rels,s.lp1_rels,s.deps_tested)
        with logfile.open("w") as f:
            w=csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow(["idx","pass","slot","arm","extract_ns","complete_ns","p","q","a4_p","a4_q"])
            for block in range(8):
                order=list(refs) if block%2==0 else list(reversed(refs))
                for idx in order:
                    n,p,q=refs[idx]
                    for slot,arm_idx in enumerate(WILLIAMS[(block+idx)%4]):
                        name=ARM_NAMES[arm_idx]
                        start=time.perf_counter_ns()
                        d,_=arms[name].factor(n,False)
                        split=time.perf_counter_ns()
                        if not 1<d<n: raise ValueError("not a divisor")
                        e,rem=divmod(n,d)
                        if rem or d*e!=n: raise ValueError("reconstruction")
                        d,e=sorted((d,e))
                        va,vb=a4(d>>64,d&MASK),a4(e>>64,e&MASK)
                        if va not in (1,2) or vb not in (1,2): raise ValueError("A4 check")
                        end=time.perf_counter_ns()
                        if (d,e)!=(p,q): raise ValueError("label mismatch")
                        w.writerow([idx,block,slot,name,split-start,end-start,d,e,va,vb])
    finally:
        for arm in arms.values(): arm.close()


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    sub=ap.add_subparsers(dest="method",required=True)
    for action,params in (("build",("source_dir","dest")),("pack",("polys","bases","eligible","directory")),
                          ("observe",("directory","masks","output")),
                          ("compare",("directory","masks","msiqs","a4lib","logfile"))):
        p=sub.add_parser(action)
        for param in params: p.add_argument(param,type=Path)
        if action in ("compare","pack","observe"):
            p.add_argument("--panel",choices=("primary","confirmation"),default="primary")
    memory_parser=sub.add_parser("memory")
    for param in ("directory","masks","msiqs","a4lib"):
        memory_parser.add_argument(param,type=Path)
    memory_parser.add_argument("mode",choices=ARM_NAMES)
    options=vars(ap.parse_args())
    {"build":build,"pack":pack,"compare":compare,"memory":memory,"observe":observe}[options.pop("method")](**options)
