"""Build three scalar baselines and the translated-tile variant in one benchmark."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parent / "lp104"), str(HERE.parent / "cm104")]
from kmpqs_profile import PIN, replace_once
from multiplier_build import header, instrument


def patched(source, variant, kernels):
    name = "mpqs" if variant == 1 else "mpqs3"
    ctx = name + "_ctx_t"
    types = """
  uint8_t cached_tile[2*16*128+64];
  unsigned tile_b0, tile_inv;
  #ifdef NATIVE_QA
  uint8_t original_scores[65536];
  #endif
"""
    source = replace_once(source, "} "+ctx+";", types+"} "+ctx+";")
    sieve = f"static void {name}_sieve({ctx} *qs)"
    start = source.index(sieve)
    end = source.index(f"static uint16_t {name}_evaluate(", start)
    old = source[start:end]
    reference = old.replace(sieve, sieve.replace("_sieve(", "_audit_original("))
    begin = old.index("/* initialize odd tiny primes */")
    fill = old.index("/* contribution of log |q(x)| */")
    endfill = old.index("16*qs->tiny_prod,lo);", fill) + len("16*qs->tiny_prod,lo);")
    a_mod = "(uint32_t)((uint64_t)qs->A % period)" if variant == 1 else "mpqs3_dbl64mod16(qs->A_dbl, qs->A_64, period)"
    b_mod = "(uint32_t)((qs->B % (int64_t)period + period) % period)" if variant == 1 else "mpqs3_dbl64mod16(qs->B_dbl, qs->B_64, period)"
    block = f"""
  const unsigned period = 16*qs->tiny_prod;
  unsigned shift = 0;
  if (!tile_active || qs->B_index == 0) {{
{old[begin:fill]}
    if (tile_active) {{
      qs->tile_inv = tile_inverse({a_mod}, period);
      qs->tile_b0 = {b_mod};
      memcpy(qs->cached_tile, qs->tinyarray, period);
      memcpy(qs->cached_tile + period, qs->cached_tile, period);
      for (unsigned j=0; j<64; ++j) qs->cached_tile[2*period+j] = qs->cached_tile[j];
      #ifdef NATIVE_QA
      ++tile_builds;
      #endif
    }}
  }} else {{
    shift = tile_phase({b_mod}, qs->tile_b0, qs->tile_inv, period);
  }}
  lo = qs->FB_log[0];
  if (tile_active)
    tile_fill(qs->sievearray, qs->sievelen, qs->sinit_tab, qs->cached_tile+shift, period, lo);
  else
    kmpqs_sieve_init(qs->sievearray, qs->sievelen, qs->sinit_tab, qs->tinyarray, period, lo);
"""
    # Preserve the stock packed additions and physical word boundaries. The padded
    # cache already includes the continuation that stock writes before every fill.
    fs = kernels.index("static inline void kmpqs_sieve_init(")
    fe = kernels.index("\n}", fs) + 2
    fill_copy = kernels[fs:fe].replace("kmpqs_sieve_init(", "tile_fill(")
    fill_copy = replace_once(fill_copy, "for (k = 0; k < 64; k++)\n\t\tpat[period + k] = pat[k % period];", "")
    source = source[:start] + "#ifdef NATIVE_QA\n" + reference + "#endif\n" + fill_copy + "\n" + old[:begin] + block + old[endfill:] + source[end:]
    invoke = f"    {name}_sieve(qs);"
    qa = f"""
#ifdef NATIVE_QA
    {name}_audit_original(qs);
    memcpy(qs->original_scores,qs->sievearray,qs->sievelen);
#endif
{invoke}
#ifdef NATIVE_QA
    if (memcmp(qs->original_scores,qs->sievearray,qs->sievelen)) abort();
    ++tile_polys;
    tile_bytes += qs->sievelen;
#endif
"""
    source = replace_once(source, invoke, qa)
    return ("#include <stdint.h>\nextern unsigned tile_active;\n"
            "extern uint64_t tile_builds,tile_bytes,tile_polys;\n"
            "extern unsigned tile_inverse(unsigned,unsigned),tile_phase(unsigned,unsigned,unsigned,unsigned);\n" + source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("yafu", type=Path)
    parser.add_argument("gmp", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    src, gmp, out = (p.resolve() for p in (args.yafu, args.gmp, args.out))
    if src == out or src in out.parents or subprocess.check_output(["git","-C",src,"rev-parse","HEAD"], text=True).strip() != PIN:
        raise ValueError("use a separate build directory and the pinned source")
    subprocess.run(["git","-C",src,"diff","--quiet",PIN], check=True)
    out.mkdir(parents=True, exist_ok=True)
    upstream = src/"factor/kmpqs"
    cc = [os.environ.get("CC","cc"), "-std=gnu11","-O3","-fno-vectorize","-fno-slp-vectorize","-DNDEBUG","-DKMPQS_NO_SIMD"]
    cc += ["-I"+str(p) for p in (upstream,src/"arith/limb",src/"include",src/"ytools",gmp/"include",out)]
    (out/"moment_weights.h").write_text(header())
    kernels = (upstream/"kmpqs_kernels.h").read_text()
    extras = []
    for path in (upstream/"kmpqs.c", src/"top/aprcl/tinyprp.c", src/"arith/limb/limb2.c", src/"ytools/ytools.c"):
        obj = out/(path.stem+".o")
        subprocess.run(cc+["-c",path,"-o",obj],check=True)
        extras.append(obj)
    lib = out/"libtile.a"
    subprocess.run(["rustc","--edition=2024","--crate-type=staticlib","-C","opt-level=3","-C","panic=abort",
                    "-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp",
                    HERE/"native_phase.rs","-o",lib],check=True)
    for variant in (1,3):
        base = f"kmpqs{variant}"
        source = (upstream/(base+".c")).read_text()
        classic = instrument(source,variant)
        for label, text in (("stock",source),("classic",classic),("cache",patched(classic,variant,kernels))):
            local = out/f"{label}{variant}.c"
            local.write_text(text)
            for mode in (("time","qa") if label=="cache" else ("time",)):
                obj = out/f"{label}{variant}_{mode}.o"
                names = [] if label=="stock" else [f"-D{base}_{s}={label}_{base}_{s}" for s in ("ctx_new","ctx_free","run","row","param")]
                flags = ["-DNATIVE_QA"] if mode=="qa" else []
                subprocess.run(cc+flags+names+["-c",local,"-o",obj],check=True)
                if label!="cache": extras.append(obj)
    for mode in ("time","qa"):
        flags = ["-DNATIVE_QA"] if mode=="qa" else []
        subprocess.run(cc+flags+[HERE/"native_bench.c",*extras,out/f"cache1_{mode}.o",out/f"cache3_{mode}.o",
                       lib,"-L"+str(gmp/"lib"),"-lgmp","-lm","-o",out/mode],check=True)
    subprocess.run(cc+[HERE/"native_pair.c",*extras,out/"cache1_time.o",out/"cache3_time.o",
                   lib,"-L"+str(gmp/"lib"),"-lgmp","-lm","-o",out/"pair"],check=True)


if __name__ == "__main__":
    main()
