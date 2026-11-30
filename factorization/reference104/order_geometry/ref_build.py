"""Build scalar YAFU references from the pinned upstream source and a 64-bit GMP."""
import argparse
import hashlib
import json
import platform
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = "aa04cda61605377f0bc1ea12c167d45aa9ebe0d0"
UNITS = (
    "factor/gmp-ecm/tinyecm.c", "factor/gmp-ecm/tinyecm_edw.c",
    "factor/gmp-ecm/microecm_edw.c", "factor/gmp-ecm/micropm1.c",
    "arith/limb/limb2.c", "factor/kmpqs/kmpqs.c", "factor/kmpqs/kmpqs1.c",
    "factor/kmpqs/kmpqs3.c", "top/aprcl/tinyprp.c", "ytools/ytools.c",
)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def body(path, start, end):
    source = path.read_text(encoding="latin1")
    begin = source.index('\n' + start) + 1
    return source[begin:source.index('\n' + end, begin)]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("yafu","gmp","out"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    src, gmp, out = args.yafu, args.gmp, args.out
    if subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip() != PIN:
        raise ValueError("unexpected YAFU version")
    subprocess.run(["git","-C",str(src),"diff","--quiet","HEAD"],check=True)
    out.mkdir(parents=True,exist_ok=True)
    # Project only two public upstream functions into a translation unit. No YAFU
    # CLI, GNFS, logging infrastructure or full-build compiler switches are needed.
    projected = out/"factor_tiny.c"
    projected.write_text('#include <stdio.h>\n#include <stdint.h>\n#include "gmp_u64.h"\n'
        '#include "tinyecm_edw.h"\n#include "microecm_edw.h"\n#include "kmpqs.h"\n'
        '#undef gmp_printf\n#define gmp_printf(...) gmp_fprintf(stderr, __VA_ARGS__)\n'
        + body(src/"arith/arith.c","void mpz_set_64(","int gmp_base10(") + '\n'
        + body(src/"factor/autofactor.c","int factor_tiny(","int factor64(") + '\n')
    cc = ["clang","-O3","-std=gnu11","-DNDEBUG","-DKMPQS_NO_SIMD","-fPIC",
          "-fvisibility=hidden","-fno-vectorize","-fno-slp-vectorize"]
    for path in (gmp/"include",src/"arith/limb",src/"include",src/"ytools",
                 src/"factor/gmp-ecm",src/"factor/kmpqs"):
        cc.extend(["-I",str(path)])
    commands, objects = [], []
    files = [src/unit for unit in UNITS] + [projected,HERE/"ref_yafu.c"]
    for file in files:
        obj = out/(file.stem+".o")
        commands.append([*cc,"-c",str(file),"-o",str(obj)])
        objects.append(str(obj))
    apple = platform.system() == "Darwin"
    lib = out/("libref.dylib" if apple else "libref.so")
    commands.append(["clang","-dynamiclib" if apple else "-shared",*objects,"-L"+str(gmp/"lib"),
                     "-lgmp","-lm","-lpthread","-o",str(lib)])
    for command in commands:
        subprocess.run(command,check=True)
    record = dict(yafu=PIN,commands=commands,clang=subprocess.check_output(["clang","--version"],text=True),
                  sha256={str(f):digest(f) for f in [*files,HERE/"ref_build.py",lib]})
    (out/"ref-build.json").write_text(json.dumps(record,indent=2)+"\n")
    print(lib)

if __name__ == "__main__":
    main()
