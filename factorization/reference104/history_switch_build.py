"""Link the scalar Rust stream policy to the previously verified TIFA driver."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from hybrid_range_study import HERE, bench
from tail_build import one


def build(wide, native, out):
    out.mkdir()
    (out / "empty").mkdir()
    (out / "arms.cfg").write_text("0 0\n1 1\n")
    for arm in ("general", "sieve"):
        shutil.copyfile(native / (arm + ".dylib"), out / (arm + ".dylib"))
    src = (native / "service.c").read_text()
    src = one(src, "#include <dlfcn.h>", "#include <dlfcn.h>\n#include <stdbool.h>")
    old = "extern uint8_t range_route(size_t,const uint32_t*,const uint8_t*,size_t);"
    src = one(src, old, "extern bool choose_sieve(size_t, uint32_t);\nextern uint32_t record_balance(uint32_t, bool);")
    src = one(src, "char line[256], extra;", "uint32_t history[3] = {0};\n    char line[256], extra;")
    old = "unsigned arm=hybrid?range_route(mpz_sizeinbase(n,2),starts,choices,used):fixed;"
    src = one(src, old, """size_t width=0, band=0;
        unsigned arm=fixed;
        if (hybrid) {
            width=mpz_sizeinbase(n,2);
            band=(width==112) ? 1 : (width==128) ? 2 : 0;
            arm=choose_sieve(width,history[band]) ? 1 : 0;
        }""")
    old = "if(mpz_cmp(p,q)>0) mpz_swap(p,q);"
    src = one(src, old, old + """
        if(hybrid && (width==96 || width==112 || width==128))
            history[band]=record_balance(history[band],mpz_sizeinbase(p,2)==mpz_sizeinbase(q,2));""")
    cfile = out / "driver.c"
    cfile.write_text(src)
    rust = HERE / "history_switch.rs"
    lib = out / "libhistory.a"
    generic = ["-C", "target-cpu=generic", "-C", "no-vectorize-loops", "-C", "no-vectorize-slp"]
    subprocess.run(["rustc", "--edition=2021", "--test", *generic, str(rust), "-o", out/"test"], check=True)
    subprocess.run([out/"test"], check=True)
    subprocess.run(["rustc", "--edition=2021", "--crate-type", "staticlib", "-O", *generic, rust, "-o", lib], check=True)
    cmds = json.loads((wide / "build.json").read_text())["commands"]
    cmd = list(next(c for c in cmds if c[-1].endswith("/runner")))
    for suffix, value in (("hybrid_range_service.c", cfile), ("route.o", lib)):
        i, = [i for i, arg in enumerate(cmd) if arg.endswith(suffix)]
        cmd[i] = str(value)
    cmd[-1] = str(out / "runner")
    subprocess.run(cmd, check=True)
    files = [out/k for k in ("general.dylib", "sieve.dylib", "runner", "driver.c", "arms.cfg")]
    files.extend([rust, Path(__file__)])
    return {p.name: bench.sha(p) for p in files}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("wide", "native", "out"):
        parser.add_argument(key, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    pins = build(args.wide, args.native, args.out)
    (args.out/"build.json").write_text(json.dumps(pins, indent=2)+"\n")
