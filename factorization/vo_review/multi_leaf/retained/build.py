"""Build a fixed fixture adapter in a new directory from supplied VO sources."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
PINS = {
    "vo_factor.c": "a0631596856c746ced564c5225698092b4fc1b0226447ee369d0708dda746058",
    "vo_siqs208.c": "ce51ed51f7675de755d9bd48952fa40f1c81b2c80da5251acee6d3d3edbc1c8b",
    "vo_siqs128.c": "05d3c82c6acda36401aa772d2aa1000aca8f605340ff77c9ccfbb9178d05e2e4",
    "vo_siqs208.h": "c961da9eb5388c5b49c80f01ebb80301bc3512180b1b3424d65dd4129063f04d",
    "vo_siqs128.h": "2a794a45707c4a134f80bba8e76b59a19ce2f86fcc089c1048a3279871bb90d1",
}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def replace_once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(old)
    return s.replace(old,new)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--vo", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--panel", choices=("original","confirmation"), default="original")
    a = ap.parse_args()
    out = a.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    for name,sha in PINS.items():
        if digest(a.vo/name) != sha:
            raise ValueError(name)
        shutil.copyfile(a.vo/name,out/name)
    fixtures = HERE.parent/"inputs.tsv" if a.panel == "original" else HERE.parent/"confirm"/"inputs.tsv"
    expected = ("9000bccea26a8d88a306ac59a95d73c2a8ce52ac59237d6095f225947bcbba65" if a.panel == "original"
                else "7067877bc36f4e0a72edb2c0a17c281a1a8ef122503b2a11caf10c6d11940bea")
    if digest(fixtures) != expected:
        raise ValueError("unexpected fixture panel")
    with fixtures.open() as f:
        ns = [int(r["n"]) for r in csv.DictReader(f,delimiter="\t")]
    words = [[f"UINT64_C({(n >> (64*i)) % 2**64})" for i in range(4)] for n in ns]
    (out/"fixtures.h").write_text("#define FIXTURE_COUNT 24\nstatic const uint64_t fixtures[24][4]={\n" +
                                  ",\n".join("{"+",".join(w)+"}" for w in words)+"};\n")
    api = out/"vo_factor.c"
    s = replace_once(api.read_text(), '#include <time.h>', '#include <time.h>\n#include "retain.h"')
    old = "        f = vo_siqs208_factor(st->ctx208, n, NULL);"
    s = replace_once(s,old,"""        partition parts = {0};
        if (fixture_collect(st->ctx208,n,&f,&parts)) {
            for (size_t i=0; i<parts.count; ++i) {
                piece v = parts.parts[i];
                u256 c = {{v.lo,v.hi,0,0}};
                if (v.prime) push_factor(st,c);
                else factor_rec(st,c);
            }
            return;
        }""")
    api.write_text(s + "\nint fixture_native_prime(uint64_t a,uint64_t b){u256 n={{a,b,0,0}};return is_prime_u256(n);}\n")
    engine = out/"vo_siqs208.c"
    s = engine.read_text()
    mark = "static void la_insert_deferred(vo_ctx208_t *ctx, int rid, u256 N, vo208_stats_t *st) {"
    s = replace_once(s,mark,'#include "retain.h"\n'+(HERE/"hook.inc").read_text()+"\n"+mark)
    pos = s.index("\nstatic void add_lpfree_row",s.index(mark))
    end = s.rindex("#ifdef VO208_TIME_PHASES",s.index(mark),pos)
    s = s[:end]+"    fixture_after_dependency(ctx,st,N);\n"+s[end:]
    mark = "#endif\n            if (!u256_is_zero(ctx->found_factor)) break;"
    s = replace_once(s,mark,"""#endif
            if (working && !report.stop && !u256_is_zero(first_divisor) &&
                stats->polys >= report.first_polys + 512) {
                report.stop=4;
                ctx->found_factor=first_divisor;
            }
            if (!u256_is_zero(ctx->found_factor)) break;""")
    s = replace_once(s,"    return ctx->found_factor;",
                     "    if (working && !u256_is_zero(first_divisor) && u256_is_zero(ctx->found_factor)) return first_divisor;\n    return ctx->found_factor;")
    engine.write_text(s)
    archive, lib = out/"partition.a", out/"retained.dylib"
    subprocess.run(["rustc","--edition=2021","--crate-type=staticlib","-C","opt-level=3",
                    "-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp",
                    str(HERE/"partition.rs"),"-o",str(archive)],check=True)
    exports = out/"exports"
    exports.write_text("_fixture_init\n_fixture_close\n_fixture_call\n_fixture_details\n")
    command = ["clang","-dynamiclib","-O3","-DNDEBUG","-DREF_VO",f"-I{out}",f"-I{HERE}",
                    str(HERE.parent/"reference/bridge.c"),str(out/"vo_siqs128.c"),str(engine),str(archive),
                    "-lm",f"-Wl,-exported_symbols_list,{exports}"]
    forced = out/"forced.dylib"
    subprocess.run(command + ["-o",str(lib)],check=True)
    subprocess.run(command + ["-DRETAIN_DEP_CAP=0","-o",str(forced)],check=True)
    # An otherwise original full control records the same ordinary native counters.
    matched_src = out/"stats_stock"
    matched_src.mkdir(exist_ok=True)
    for name in PINS:
        shutil.copyfile(a.vo/name,matched_src/name)
    stock_api = matched_src/"vo_factor.c"
    stock_api.write_text(replace_once(stock_api.read_text(),old,
                         "        vo208_stats_t counters;\n        f = vo_siqs208_factor(st->ctx208, n, &counters);"))
    matched = out/"stats_stock.dylib"
    subprocess.run(["clang","-dynamiclib","-O3","-DNDEBUG","-DREF_VO",f"-I{matched_src}",f"-I{out}",
                    str(HERE.parent/"reference/bridge.c"),str(matched_src/"vo_siqs128.c"),
                    str(matched_src/"vo_siqs208.c"),"-lm","-Wl,-exported_symbol,_fixture_init",
                    "-Wl,-exported_symbol,_fixture_close","-Wl,-exported_symbol,_fixture_call",
                    "-o",str(matched)],check=True)
    print(json.dumps({"sha256":{f.name:digest(f) for f in [fixtures,api,engine,HERE/"partition.rs",lib,forced,matched]},
                      "compiler":subprocess.check_output(["clang","--version"],text=True).splitlines()[0],
                      "rustc":subprocess.check_output(["rustc","--version"],text=True).strip()},indent=2))


if __name__ == "__main__":
    main()
