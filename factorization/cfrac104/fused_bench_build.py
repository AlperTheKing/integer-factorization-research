"""Instrument and compile private copies of the two pinned scalar sieve kernels."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"cm104"))
from kmpqs_profile import PIN, replace_once


def instrument(source,v):
    fun="mpqs" if v==1 else "mpqs3"
    macro=fun.upper()
    start=source.index(f"static void {fun}_decompose(")
    end=source.index(f"static int {fun}_matrix_init(",start)
    decomp=source[start:end]
    offset=4 if v==1 else 6
    root="(FusedWord)(uint64_t)axb" if v==1 else "((FusedWord)axb[2]<<64 | (FusedWord)axb[1]<<32 | axb[0])"
    hook=f"if (fb_enabled && fb_accept({root},rels[i]+{offset},ulqx)) return;"
    full="if (ulqx==1) {\n#ifdef "+macro+"_STAT"
    decomp=replace_once(decomp,full,"if (ulqx==1) {\n      "+hook+"\n#ifdef "+macro+"_STAT")
    # Both native paths retain this partial once the hash table accepted the key.
    partial=f"      if (lpi=={macro}_HASH_OVERFLOW)"
    pos=decomp.index(partial)
    pos=decomp.index("\n",pos)+1
    decomp=decomp[:pos]+"      "+hook+"\n"+decomp[pos:]
    source=source[:start]+decomp+source[end:]
    start=source.index(f"static int {fun}_factor0(")
    end=source.index(f"void *kmpqs{v}_ctx_new(",start)
    body=source[start:end]
    marker=f"  while (1) {{\n    if (!{fun}_next_pol(qs))"
    init=r"""
  ++fb_attempts;
  fb_k=qs->multiplier;
  if (fb_enabled) {
    unsigned primes[MACRO_MAX_FBSIZE+32], used=0;
    if (qs->nFBk+qs->nFB+qs->nAdiv_total>MACRO_MAX_FBSIZE+32) abort();
    for (unsigned j=0;j<qs->nFBk;++j) primes[used++]=qs->FBk[j];
    for (unsigned j=0;j<qs->nFB;++j) primes[used++]=qs->FB[2*j];
    for (unsigned j=0;j<qs->nAdiv_total;++j) primes[used++]=qs->Adiv_all[j];
    if (fb_start(N,qs->multiplier,primes,used)) goto fused_done;
  }
""".replace("MACRO",macro)
    body=replace_once(body,marker,init+marker)
    body=replace_once(body,f"    {fun}_sieve(qs);",f"    ++fb_polys;\n    {fun}_sieve(qs);")
    marker=f"      {fun}_decompose(qs);"
    body=replace_once(body,marker,marker+"\n      if (fb_divisor) goto fused_done;")
    marker="  return -1;\n}"
    ret=r"""
fused_done:
  {
    FusedWord d=fb_divisor;
    uint64_t words[2]={(uint64_t)d,(uint64_t)(d>>64)};
    mpz_import(qs->factors[0],2,-1,sizeof(uint64_t),0,0,words);
    if (mpz_cmp_ui(qs->factors[0],1)<=0 || mpz_cmp(qs->factors[0],N)>=0 ||
        !mpz_divisible_p(N,qs->factors[0])) abort();
    mpz_divexact(qs->factors[1],N,qs->factors[0]);
    if (mpz_sizeinbase(qs->factors[0],2)>max_bits ||
        mpz_sizeinbase(qs->factors[1],2)>max_bits) return 0;
    qs->nfactors=2;
    *factors=qs->factors;
    return 2;
  }
"""
    body=replace_once(body,marker,"  return -1;\n"+ret+"}")
    return '#include "fused_bench_hook.h"\n'+source[:start]+body+source[end:]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("src","out","refs","gmp","flint","mpfr"): ap.add_argument(name,type=Path)
    a=ap.parse_args()
    src,out,refs=(p.resolve() for p in (a.src,a.out,a.refs))
    if src==out or src in out.parents: raise ValueError("build outside pinned checkout")
    git=["git","-C",str(src)]
    if subprocess.check_output([*git,"rev-parse","HEAD"],text=True).strip()!=PIN:
        raise ValueError("incorrect pinned YAFU revision")
    subprocess.run([*git,"diff","--quiet",PIN],check=True)
    out.mkdir(parents=True,exist_ok=True)
    up=src/"factor/kmpqs"
    cc=[os.getenv("CC","cc"),"-std=gnu11","-O3","-DNDEBUG","-DKMPQS_NO_SIMD"]
    cc+=["-I"+str(p) for p in (HERE,up,src/"arith/limb",src/"include",src/"ytools",
                                a.gmp/"include",a.flint/"include",a.mpfr/"include")]
    objects=[]
    for v in (1,3):
        name=f"kmpqs{v}"
        text=instrument((up/(name+".c")).read_text(),v)
        path=out/(name+".c")
        path.write_text(text)
        obj=out/(name+".o")
        rename=["-D"+name+"_"+s+"=fb_"+name+"_"+s for s in ("run","ctx_new","ctx_free","row","param")]
        subprocess.run(cc+rename+["-c",str(path),"-o",str(obj)],check=True)
        objects.append(str(obj))
    subprocess.run(cc+[str(HERE/"fused_bench.c"),str(HERE/"fused.c"),*objects,
                       str(refs/"kmpqs1.o"),str(refs/"kmpqs3.o"),str(refs/"stock/libasal_kmpqs.a"),
                       "-L"+str(a.gmp/"lib"),"-L"+str(a.flint/"lib"),"-lflint","-lgmp","-lm","-o",str(out/"bench")],check=True)


if __name__=="__main__": main()
