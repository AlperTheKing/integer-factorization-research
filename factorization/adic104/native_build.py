"""Build private, score-modified copies of the pinned portable Kleinjung kernels."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parent / "lp104"), str(HERE.parent / "cm104")]
from kmpqs_profile import PIN, replace_once
from multiplier_build import header, instrument as classical_scoring


def instrument(source, variant, audit=False):
    prefix = "mpqs" if variant == 1 else "mpqs3"
    source = classical_scoring(source, variant)
    source = replace_once(source, "  jmp_buf jmpbuf;", "  jmp_buf jmpbuf;\n  AdicPlan ad_plan;")
    accept = f"  qs->accept={prefix}_param[n][4];"
    source = replace_once(source, accept, accept + """
  if (ad_tighten > 6 || ad_tighten >= qs->accept) abort();
  qs->accept -= ad_tighten;""")
    source = replace_once(source, "    sv[i]+=6*lo;", "    sv[i]+=(ad_mode >= 3 ? 5 : 6)*lo;")
    marker = f"  while (1) {{\n    if (!{prefix}_next_pol(qs))"
    source = replace_once(source, marker, """  ++ad_stats.attempts;
  if (ad_mode)
    ad_prepare(&qs->ad_plan,qs->kN,qs->FB,qs->FB_log,qs->nFB,ad_mode);
""" + marker)
    sieve = f"    {prefix}_sieve(qs);"
    suffix = "_64" if variant == 3 else ""
    source = replace_once(source, sieve, sieve + f"""
    if (ad_mode)
      ad_apply(&qs->ad_plan,(int64_t)qs->A{suffix},(int64_t)qs->B{suffix},
               qs->disp,qs->sievearray,qs->sievelen,ad_mode);
    ++ad_stats.polys;
    ad_stats.positions += qs->sievelen;""")
    evaluate = f"    ev={prefix}_evaluate(qs);"
    source = replace_once(source, evaluate, evaluate + "\n    ad_stats.survivors += ev;")
    if audit:
        check = f"""
    if (ad_mode != 4) abort();
    uint8_t *ad_floor = malloc(qs->sievelen);
    if (!ad_floor) abort();
    memcpy(ad_floor,qs->sievearray,qs->sievelen);
    ad_mode = 0;
    {prefix}_sieve(qs);
    ad_mode = 4;
    ad_audit({variant},qs->kN,qs->FB,qs->FB_log,qs->nFB,
             (int64_t)qs->A{suffix},(int64_t)qs->B{suffix},qs->disp,qs->sievelen,
             qs->sievearray,ad_floor,&qs->ad_plan);
    memcpy(qs->sievearray,ad_floor,qs->sievelen);
    free(ad_floor);"""
        source = replace_once(source, sieve, sieve + check)
        source = '#include "native_check.h"\n' + source
    return '#include "native_plan.h"\n' + source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("yafu", "out", "gmp", "flint", "mpfr"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--audit", action="store_true", help="cross-check native sieve bytes on every polynomial")
    parser.add_argument("--stock", type=Path, help="with --audit, link native_check using this stock archive")
    args = parser.parse_args()
    if args.stock and not args.audit:
        parser.error("--stock requires --audit")
    src, out = args.yafu.resolve(), args.out.resolve()
    if out == src or src in out.parents:
        raise ValueError("build outside the upstream checkout")
    git = ["git", "-C", str(src)]
    if subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise ValueError("incorrect YAFU revision")
    subprocess.run([*git, "diff", "--quiet", PIN], check=True)
    out.mkdir(parents=True, exist_ok=True)
    (out / "moment_weights.h").write_text(header())
    upstream = src / "factor/kmpqs"
    includes = [HERE, out, upstream, src / "arith/limb", src / "ytools", src / "include"]
    includes.extend(path.resolve() / "include" for path in (args.gmp, args.flint, args.mpfr))
    cc = [os.environ.get("CC", "cc"), "-std=gnu11", "-O3", "-DNDEBUG", "-DKMPQS_NO_SIMD"]
    cc.extend("-I" + str(path) for path in includes)
    for variant in (1, 3):
        name = f"kmpqs{variant}"
        local = out / f"ad_{name}.c"
        local.write_text(instrument((upstream / f"{name}.c").read_text(), variant, args.audit))
        renames = ["-D" + name + "_" + sym + "=ad_" + name + "_" + sym
                   for sym in ("ctx_new", "ctx_free", "run", "row", "param")]
        subprocess.run([*cc, *renames, "-c", str(local), "-o", str(local.with_suffix(".o"))], check=True)
    subprocess.run([*cc, "-c", str(HERE / "native_adic.c"), "-o", str(out / "native_adic.o")], check=True)
    if args.stock:
        objects = [str(out / (name + ".o")) for name in ("ad_kmpqs1", "ad_kmpqs3", "native_adic")]
        subprocess.run([*cc, "-Wall", "-Wextra", "-Werror", str(HERE / "native_check.c"),
                        *objects, str(args.stock.resolve()), "-L" + str(args.gmp.resolve() / "lib"),
                        "-lgmp", "-lm", "-o", str(out / "native_check")], check=True)



if __name__ == "__main__":
    main()
