"""Build private classical-score MPQS copies with feedback from stored partial relations."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"lp104"))
sys.path.insert(0,str(HERE.parent/"cm104"))
from multiplier_build import header, instrument as classical_score
from kmpqs_profile import PIN, replace_once


def instrument(source,v,refined=False):
    f="mpqs" if v==1 else "mpqs3"
    if refined:
        source=replace_once(source,"} "+f+"_ctx_t;","  PairCache learned;\n} "+f+"_ctx_t;")
    else:
        source=replace_once(source,"  jmp_buf jmpbuf;","  jmp_buf jmpbuf;\n  PairCache learned;")
    source=replace_once(source,f"  while (1) {{\n    if (!{f}_next_pol(qs))",
        f"  qs->learned.count=0; qs->learned.largest=0;\n  while (1) {{\n    if (!{f}_next_pol(qs))")
    a,b=("qs->A","qs->B") if v==1 else ("qs->A_64","(int64_t)qs->B_64")
    check="" if v==1 else """
    if (pair_counting && (qs->A_dbl<=0 || qs->A_dbl>=0x1p62 || fabs(qs->B_dbl)>=0x1p62))
      abort();"""
    mark=check+f"""
    if (pair_mode || pair_counting)
      pair_mark(&qs->learned,qs->sievearray,qs->sievelen,{a},{b},qs->disp,qs->FB_log[0]);"""
    source=replace_once(source,f"    {f}_sieve(qs);",f"    {f}_sieve(qs);"+mark)
    audit="""
    if (pair_counting) {
      unsigned kept_native=0;
      for (unsigned si=0;si<ev;++si) kept_native+=!pair_added(qs->rel_buffer[si][0]);
      if (kept_native>pair_original) abort();
      pair_stats.native_lost+=pair_original-kept_native;
      pair_stats.candidates+=ev;
    }"""
    source=replace_once(source,f"    ev={f}_evaluate(qs);",f"    ev={f}_evaluate(qs);"+audit)
    root="(uint64_t)axb" if v==1 else "((__uint128_t)axb[2]<<64 | (uint64_t)axb[1]<<32 | axb[0])"
    part=f"""
      if (lpi==qs->nprels && pair_targeted() && pair_accepts(&qs->learned,lp)) {{
        uint32_t root=(uint32_t)({root}%lp);
        if (pair_counting && (uint64_t)root*root%lp!=mpz_fdiv_ui(qs->kN,lp)) abort();
        pair_store(&qs->learned,lp,root);
      }}
      if (pair_counting && lpi<qs->nprels) {{
        ++pair_stats.pairs;
        pair_stats.promoted_pairs+=pair_added(rels[i][0]);
      }}
"""
    marker="      if (lpi<qs->nprels) {"
    source=replace_once(source,marker,part+marker)
    marker="    if (ulqx==1) {\n#ifdef"
    source=replace_once(source,marker,"    if (ulqx==1) {\n      if (pair_counting) ++pair_stats.full;\n#ifdef")
    return '#include "paired.h"\n'+source


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path)
    ap.add_argument('reference',type=Path)
    ap.add_argument('--refined',action='store_true')
    args=ap.parse_args()
    out,ref=args.out.resolve(),args.reference.resolve()
    src,gmp,flint,mpfr=(Path(os.environ[key]).resolve() for key in ("YAFU_SRC","GMP_PREFIX","FLINT_PREFIX","MPFR_PREFIX"))
    git=["git","-C",str(src)]
    if src==out or src in out.parents or subprocess.check_output([*git,"rev-parse","HEAD"],text=True).strip()!=PIN:
        raise ValueError("build outside the pinned clean checkout")
    subprocess.run([*git,"diff","--quiet",PIN],check=True)
    out.mkdir(parents=True,exist_ok=True)
    (out/"moment_weights.h").write_text(header())
    up=src/"factor/kmpqs"
    cc=[os.getenv("CC","cc"),"-std=gnu11","-O3","-DNDEBUG","-DKMPQS_NO_SIMD"]
    cc+=["-I"+str(p) for p in (HERE,up,src/"arith/limb",src/"include",src/"ytools",gmp/"include",flint/"include",mpfr/"include")]
    extra=[]
    if args.refined: cc.append("-DPAIR_REFINED")
    for v in (1,3):
        name=f"kmpqs{v}"
        source=out/(name+".c")
        source.write_text(instrument(classical_score((up/source.name).read_text(),v),v,args.refined))
        for prefix in (("ad","silent") if args.refined else ("ad",)):
            rename=[f"-D{name}_{s}={prefix}_{name}_{s}" for s in ("ctx_new","ctx_free","run","param","row")]
            target=str(out/(prefix+"_"+name+".o"))
            if prefix=="silent":
                rename.append("-DPAIR_COUNTER_FREE")
                extra.append(target)
            subprocess.run(cc+rename+["-c",str(source),"-o",target],check=True)
    subprocess.run(cc+["-c",str(HERE/"paired_state.c"),"-o",str(out/"native_adic.o")],check=True)
    modes="paired_refined.h" if args.refined else "paired_modes.h"
    subprocess.run(["sh","bench_build.sh",str(ref),str(out),str(out/"bench"),modes,*extra],cwd=HERE,check=True)


if __name__=="__main__": main()
