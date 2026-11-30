"""Build reference, verification and timed executables from a pinned YAFU checkout."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lp104"))
from multiplier_build import header, instrument


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"upstream anchor mismatch at {old}")
    return text.replace(old, new)


def patch(source, variant):
    family = "mpqs" if variant == 1 else "mpqs3"
    source = replace(source, "} " + family + "_ctx_t;",
                     "  void *period_state;\n} " + family + "_ctx_t;")
    source = replace(source, "  return qs;", "  qs->period_state=pr_period_new();\n  return qs;")
    source = replace(source, "  if (qs==NULL) return;", "  if (qs==NULL) return;\n  pr_period_free(qs->period_state);")
    begin = f"  err={family}_factor0(qs, N,max_bits,factors,0);"
    source = replace(source, begin, "  if (period_cap) pr_period_reset(qs->period_state);\n" + begin)
    call = "kmpqs_sieve_fb(qs->sievearray,qs->sievelen,qs->FB,qs->FB_start,qs->FB_log,qs->sievebegin);"
    impl = """unsigned period_start = qs->sievebegin;
#ifdef PERIOD_AUDIT
  uint8_t *expected = calloc((size_t)qs->sievelen+1,1);
  if (!expected) abort();
  memcpy(expected,qs->sievearray,qs->sievelen);
  kmpqs_sieve_fb(expected,qs->sievelen,qs->FB,qs->FB_start,qs->FB_log,qs->sievebegin);
#endif
  if (period_cap)
    period_start=pr_period_paint(qs->period_state,qs->sievearray,qs->sievelen,qs->FB,
                                 qs->FB_start,qs->FB_log,qs->sievebegin,qs->nFB,period_cap);
  kmpqs_sieve_fb(qs->sievearray,qs->sievelen,qs->FB,qs->FB_start,qs->FB_log,period_start);
#ifdef PERIOD_AUDIT
  if (memcmp(expected,qs->sievearray,qs->sievelen)) abort();
  free(expected);
  ++period_polys;
  period_bytes+=qs->sievelen;
  period_bundled+=period_start-qs->sievebegin;
  period_used+=(period_start>qs->sievebegin);
#endif"""
    return '#include "branches_hook.h"\n' + replace(source, call, impl)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("yafu", "out", "gmp", "flint", "mpfr"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    src, out, gmp, flint, mpfr = [getattr(args,k).resolve() for k in ("yafu","out","gmp","flint","mpfr")]
    if src == out or src in out.parents:
        raise ValueError("use a separate build directory")
    out.mkdir(parents=True, exist_ok=True)
    wrapper = out / "scalar-cc"
    wrapper.write_text('#!/bin/sh\nexec "${CLANG:-clang}" -fno-vectorize -fno-slp-vectorize "$@"\n')
    wrapper.chmod(0o755)
    env = dict(os.environ, CC=str(wrapper))
    ref = out / "reference"
    subprocess.run([sys.executable, "-B", HERE.parent / "lp104/multiplier_build.py",
                    src, ref, gmp, flint, mpfr], check=True, env=env)
    subprocess.run(["rustc", "--edition=2021", "--crate-type=staticlib", "-Copt-level=3",
                    "-Cpanic=abort", "-Ctarget-cpu=generic", "-Cno-vectorize-loops",
                    "-Cno-vectorize-slp", HERE / "branches.rs", "-o", out / "libbranches.a"], check=True)
    includes = [HERE, ref, src/"factor/kmpqs", src/"arith/limb", src/"ytools",
                src/"include", gmp/"include", flint/"include", mpfr/"include"]
    cc = [wrapper, "-std=gnu11", "-O3", "-DNDEBUG", "-DKMPQS_NO_SIMD", *["-I"+str(d) for d in includes]]
    for mode in ("audit", "timed"):
        flags = ["-DPERIOD_AUDIT"] if mode == "audit" else []
        objects = []
        for variant in (1, 3):
            name = f"kmpqs{variant}"
            local = out / f"period_{name}.c"
            local.write_text(patch(instrument((src/"factor/kmpqs"/(name+".c")).read_text(), variant), variant))
            rename = [f"-D{name}_{s}=period_{name}_{s}" for s in ("ctx_new","ctx_free","run","param","row")]
            obj = out / f"{mode}-{name}.o"
            subprocess.run([*cc, *flags, *rename, "-c", local, "-o", obj], check=True)
            objects.append(obj)
        libs = ["-L"+str(flint/"lib"), "-L"+str(gmp/"lib"), "-lflint", "-lgmp", "-lm", "-lpthread", "-ldl"]
        subprocess.run([*cc, *flags, HERE/"branches_driver.c", *objects, ref/"kmpqs1.o", ref/"kmpqs3.o",
                        ref/"stock/libasal_kmpqs.a", out/"libbranches.a", *libs, "-o", out/mode], check=True)


if __name__ == "__main__":
    main()
