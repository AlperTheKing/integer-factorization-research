"""Build timed and independently instrumented polynomial-prefix diagnostic kernels."""
import argparse
from pathlib import Path
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parent/"lp104"),str(HERE.parent/"cm104")]
from kmpqs_profile import PIN, replace_once
from multiplier_build import header, instrument


def prefix_source(raw,v,audit):
    fn = "mpqs" if v == 1 else "mpqs3"
    src = instrument(raw,v)
    i = src.index(f"static int {fn}_factor0(")
    end = src.index(f"void *kmpqs{v}_ctx_new(",i)
    body = src[i:end]
    start = body.index("  while (1) {")
    sieve = body.index(f"    {fn}_sieve(qs);",start)
    next_poly = body[start:sieve]
    bound = "  ++prefix_attempts;\n" if audit else ""
    # These barriers have no executed instructions in Clang or GCC. Their
    # memory clobber preserves writes even though no relation is returned.
    barrier = '    __asm__ volatile("" : : "r"(qs), "r"(qs->sievearray) : "memory");\n'
    body = body[:start] + bound + barrier + """  *factors = NULL;
  if (prefix_stage == 0) return PREFIX_STATUS;
""" + next_poly
    if audit:
        word = "_64" if v == 3 else ""
        body += f"""    ++prefix_polys;
    prefix_positions += qs->sievelen;
    prefix_word(qs->sievelen); prefix_word(qs->disp);
    prefix_word((uint64_t)qs->A{word}); prefix_word((uint64_t)qs->B{word});
    prefix_word(qs->multiplier);
"""
    body += f"    if (prefix_stage == 2) {fn}_sieve(qs);\n" + barrier
    body += "    if (!--prefix_remaining) return PREFIX_STATUS;\n  }\n}\n\n"
    return '#include "prefix.h"\n' + src[:i] + body + src[end:]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("src","out","classical","gmp","flint","mpfr"):
        ap.add_argument(arg,type=Path)
    args = ap.parse_args()
    src,out,base = [p.resolve() for p in (args.src,args.out,args.classical)]
    if src == out or src in out.parents:
        raise ValueError("build outside the upstream checkout")
    git = ["git","-C",str(src)]
    if subprocess.check_output([*git,"rev-parse","HEAD"],text=True).strip() != PIN:
        raise ValueError("unexpected YAFU version")
    subprocess.run([*git,"diff","--quiet",PIN],check=True)
    out.mkdir(parents=True,exist_ok=True)
    (out/"moment_weights.h").write_text(header())
    upstream = src/"factor/kmpqs"
    includes = [HERE,upstream,src/"arith/limb",src/"include",src/"ytools"]
    includes += [p.resolve()/"include" for p in (args.gmp,args.flint,args.mpfr)]
    cc = [os.environ.get("CC","cc"),"-std=gnu11","-O3","-DNDEBUG","-DKMPQS_NO_SIMD",*["-I"+str(p) for p in includes]]
    objects = []
    for audit,alias in ((False,"pf"),(True,"pfa")):
        for v in (1,3):
            name = f"kmpqs{v}"
            path = out/f"{alias}_{name}.c"
            path.write_text(prefix_source((upstream/(name+".c")).read_text(),v,audit))
            obj = path.with_suffix(".o")
            renames = ["-D"+name+"_"+s+"="+alias+"_"+name+"_"+s
                       for s in ("ctx_new","ctx_free","run","param","row")]
            subprocess.run([*cc,*renames,"-c",str(path),"-o",str(obj)],check=True)
            objects.append(str(obj))
    subprocess.run([*cc,str(HERE/"prefix.c"),*objects,str(base/"kmpqs1.o"),str(base/"kmpqs3.o"),
                    str(base/"stock/libasal_kmpqs.a"),"-L"+str(args.gmp.resolve()/"lib"),
                    "-L"+str(args.flint.resolve()/"lib"),"-lflint","-lgmp","-lm","-o",str(out/"prefix")],check=True)


if __name__ == "__main__":
    main()
