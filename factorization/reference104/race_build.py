"""Build the cooperative race provider from an independently pinned TIFA package."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from hybrid_shape_build import ROOT_PRODUCT, digest, replace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tifa104"))
from build_variant import compile_objects, source_root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("release", "package", "wide", "out"):
        parser.add_argument(key, type=lambda s: Path(s).resolve())
    a = parser.parse_args()
    archive = a.package / "libtifa-root-product.a"
    assert digest(archive) == ROOT_PRODUCT
    assert subprocess.check_output(["ar", "p", archive, "siqs.c.o"]) == (a.package/"siqs.c.o").read_bytes()
    a.out.mkdir(exist_ok=True)
    root = source_root(a.release) / "lib"
    siqs = (a.package/"siqs.c").read_text()
    siqs = replace(siqs, "    uint32_t fills        = 0;\n", "")
    siqs = replace(siqs, "if (((++fills & 15) == 0) && tifa_should_stop()) {",
                   "if (tifa_should_stop()) {")
    # The worker-managed QS uses upstream's original polling. Only the scalar
    # QS in the heterogeneous race has an external cancellation callback.
    factor = (root/"algo/src/tifa_factor.c").read_text()
    factor += """
bool race_native_prepass(mpz_ptr factor, mpz_srcptr n) {
    pthread_once(&ecm_schedule_once, build_ecm_schedule);
    return ecm_schedule_prepass(factor, n, ecm_schedule,
                                TFACTOR_ECM_BUDGET_UNBALANCED, TFACTOR_ECM_FBITS);
}
"""
    objects = compile_objects(a.release, a.out/"object", {"siqs.c":siqs, "tifa_factor.c":factor})
    commands = json.loads((a.wide/"build.json").read_text())["commands"]
    clang = next(cmd.copy() for cmd in commands if cmd[-1].endswith("/runner"))
    pos = next(i for i,v in enumerate(clang) if v.endswith("hybrid_range_service.c"))
    output = a.out/"libracenative.dylib"
    native = next(cmd for cmd in commands if cmd[-1].endswith("/combined.dylib"))
    includes = [v for v in native if v.startswith("-I")]
    export = ["race_qs", "race_ecm", "race_general", "race_long", "race_verify",
              "race_qs_workers", "race_long_workers", "race_general_workers", "race_cpu_ns"]
    clang[pos:pos+2] = ["-dynamiclib", "-Wl,-install_name,@rpath/libracenative.dylib",
                        *["-Wl,-exported_symbol,_" + n for n in export],
                        *includes, str(HERE/"race_native.c"), *map(str,objects), str(archive)]
    clang[-1] = str(output)
    subprocess.run(clang, check=True)
    pins = {p.name:digest(p) for p in (Path(__file__), HERE/"race_native.c", archive,
                                         a.package/"siqs.c", root/"algo/src/tifa_factor.c", output)}
    (a.out/"build.json").write_text(json.dumps(pins, indent=2) + "\n")


if __name__ == "__main__":
    main()
