"""Build an untimed observer of the pinned, classically scored scalar MPQS."""
import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "lp104"))
from multiplier_build import header, instrument


def once(source, needle, change):
    if source.count(needle) != 1:
        raise ValueError(f"missing or ambiguous upstream hook: {needle}")
    return source.replace(needle, change)


def observed(source, v):
    name = "mpqs" if v == 1 else "mpqs3"
    s = instrument(source, v)
    a = "qs->A" if v == 1 else "qs->A_64"
    b = "qs->B" if v == 1 else "qs->B_64"
    c = "qs->C" if v == 1 else "qs->C_64"
    guard = "" if v == 1 else "if (fabs(qs->B_dbl)>=0x1p62 || qs->A_dbl>=0x1p62) abort();"
    needle = f"    ev={name}_evaluate(qs);"
    hook = r"""
    GUARD
    oracle_scores(qs->sievearray,qs->sievelen);
    EVAL
    {
      struct oracle_prime fb[4096];
      unsigned len=0;
      if (qs->nFB+qs->nAdiv_total+qs->nFBk>4096) abort();
      for (unsigned j=0;j<qs->nFB;j++)
        fb[len++]=(struct oracle_prime){qs->FB[2*j],qs->FB_log[j]};
      for (unsigned j=0;j<qs->nAdiv_total;j++)
        fb[len++]=(struct oracle_prime){qs->Adiv_all[j],qs->Adiv_log[j]};
      for (unsigned j=0;j<qs->nFBk;j++)
        fb[len++]=(struct oracle_prime){qs->FBk[j],qs->FBk_log[j]};
      oracle_poly(qs->N,qs->multiplier,qs->pmax,(int64_t)AVAL,(int64_t)BVAL,
                  (uint64_t)CVAL,qs->sievelen,qs->disp,fb,len,qs->nFB,qs->rel_buffer,ev);
    }"""
    hook = hook.replace("GUARD",guard).replace("EVAL",needle).replace("AVAL",a).replace("BVAL",b).replace("CVAL",c)
    s = once(s,needle,hook)
    start = f"static void {name}_decompose("
    end = f"static int {name}_matrix_init("
    i,j = s.index(start),s.index(end)
    part = s[i:j]
    part = once(part,"ind=rels[i][0];","ind=rels[i][0];\n    unsigned oi=ind, ot=qs->nrels+qs->nprels+qs->ncrels;")
    part = once(part,"next: ;",'next: if (ot!=qs->nrels+qs->nprels+qs->ncrels) printf("K %u %u\\n",oi,ulqx);')
    return '#include "oracle.h"\n' + s[:i] + part + s[j:]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("yafu","build","gmp"):
        ap.add_argument(key,type=Path)
    par = ap.parse_args()
    src, out, gmp = [getattr(par,k).resolve() for k in ("yafu","build","gmp")]
    if src==out or src in out.parents:
        raise ValueError("build outside upstream checkout")
    out.mkdir(parents=True,exist_ok=True)
    subprocess.run(["sh",str(HERE.parent/"batch104/build_qs.sh"),str(src),str(out/"stock"),str(gmp/"include")],check=True)
    (out/"moment_weights.h").write_text(header())
    flags = ["cc","-std=gnu11","-O3","-DNDEBUG","-DKMPQS_NO_SIMD"]
    flags += ["-I"+str(p) for p in [HERE,src/"factor/kmpqs",src/"arith/limb",src/"include",src/"ytools",gmp/"include"]]
    objs = []
    for v in (1,3):
        p = out/f"kmpqs{v}.c"
        p.write_text(observed((src/"factor/kmpqs"/p.name).read_text(),v))
        obj = p.with_suffix(".o")
        subprocess.run(flags+["-c",str(p),"-o",str(obj)],check=True)
        objs.append(str(obj))
    subprocess.run(flags+[str(HERE/"oracle.c"),*objs,str(out/"stock/libasal_kmpqs.a"),
                          "-L"+str(gmp/"lib"),"-lgmp","-lm","-o",str(out/"oracle")],check=True)


if __name__ == "__main__":
    main()
