"""Build the fixed p<=509 Rust lookup atop the verified generic TIFA 0.5.1 build."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess


def run(command, **kwargs):
    subprocess.run(command, check=True, **kwargs)


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"unexpected TIFA source at {old[:50]}")
    return source.replace(old, new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("stock_directory", "new_output", "gmp", "flint", "mpfr"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    stock = args.stock_directory.resolve()
    bld = stock / "build"
    src = stock / "tifa_factor-0.5.1"
    archive = bld / "lib/libtifa.a"
    out = args.new_output.resolve()
    out.mkdir()
    here = Path(__file__).resolve().parent
    flags = ["--edition=2021", "-O", "-C", "target-cpu=generic", "-C", "no-vectorize-loops",
             "-C", "no-vectorize-slp", "-C", "panic=abort"]
    generator = out / "roots-generator"
    run(["rustc", *flags, here / "roots_generate.rs", "-C", f"link-arg={archive}",
         "-C", f"link-arg=-L{args.gmp.resolve() / 'lib'}", "-C", "link-arg=-lgmp",
         "-C", "link-arg=-lm", "-C", "link-arg=-lpthread", "-o", generator])
    table = out / "roots_table.rs"
    with table.open("xb") as f:
        run([generator], stdout=f)
    rust_obj = out / "roots.o"
    run(["rustc", *flags, "--crate-type=lib", "--emit=obj", here / "roots.rs", "-o", rust_obj],
        env=dict(os.environ, TIFA_ROOTS_GENERATED=str(table)))
    data = json.loads((bld / "compile_commands.json").read_text())
    record, = (r for r in data if r["file"].endswith("/siqs.c"))
    stock_file = Path(record["file"])
    content = stock_file.read_bytes()
    if hashlib.sha256(content).hexdigest() != "5c47926b8c410e68c57c59d232f3890309482c02610d1e0d200a6a2d58413f35":
        raise ValueError("expected TIFA 0.5.1 siqs.c")
    base = shlex.split(record["command"])
    if not {"-fno-vectorize", "-fno-slp-vectorize"} <= set(base):
        raise ValueError("stock compiler flags are not scalar")
    source = replace_once(content.decode(), '#include "siqs_sieve.h"', '''#include "siqs_sieve.h"
extern uint32_t tifa_rust_root(uint32_t, uint32_t);
#ifdef TIFA_COUNT_FIXED_ROOTS
static uint64_t fixed_hits, other_calls;
__attribute__((destructor)) static void print_root_counts(void) {
    fprintf(stderr, "fixed_roots=%llu other_roots=%llu\\n",
            (unsigned long long) fixed_hits, (unsigned long long) other_calls);
}
#define FIXED_HIT() (++fixed_hits)
#define OTHER_CALL() (++other_calls)
#else
#define FIXED_HIT() ((void)0)
#define OTHER_CALL() ((void)0)
#endif''')
    old = "t = (ip < nknown) ? sqrtm_qr(nmodp, *prime) : sqrtm(nmodp, *prime);"
    source = replace_once(source, old, """if (ip <= 96) {
            FIXED_HIT();
            t = tifa_rust_root(ip, nmodp);
        } else {
            OTHER_CALL();
            """ + old + """
        }""")
    old = "t = (nmodp == 0) ? 0 : sqrtm(nmodp, p);"
    source = replace_once(source, old, "if (nmodp != 0) OTHER_CALL();\n            " + old)
    new_source = out / "siqs.c"
    new_source.write_text(source)
    cflags = ["-O3", "-DNDEBUG", "-fno-vectorize", "-fno-slp-vectorize", "-U__ARM_NEON",
              "-U__SSE2__", "-DTIFA_NO_SIEVE_GROUPS", "-DTIFA_NO_AVX512", "-std=c11"]
    includes = [bld, src / "lib/algo/include", src / "lib/utils/include", src / "lib/data/include",
                args.flint / "include", args.gmp / "include", args.mpfr / "include"]
    for suffix in ["", "-counts"]:
        obj = out / f"siqs{suffix}.o"
        cc = base.copy()
        cc[cc.index("-o") + 1] = str(obj)
        cc[cc.index(record["file"])] = str(new_source)
        if suffix:
            cc.append("-DTIFA_COUNT_FIXED_ROOTS")
        run(cc, cwd=record["directory"])
        run([base[0], *cflags, *(f"-I{i.resolve()}" for i in includes), here.parent / "hasse104/tifa_driver.c",
             obj, rust_obj, archive, f"-L{args.flint.resolve() / 'lib'}", "-lflint",
             f"-L{args.gmp.resolve() / 'lib'}", "-lgmp", "-pthread", "-lm",
             "-o", out / f"tifa-service{suffix}"])


if __name__ == "__main__":
    main()
