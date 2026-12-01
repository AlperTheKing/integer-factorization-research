"""Compile only the manifest adapter against an existing stock standalone YAFU build."""
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
SOURCE = Path(os.environ.get("YAFU_BUILD", "/private/tmp/vo-holdout-yafu-trial")).resolve()
OUT = SOURCE / "holdout-adapter"
PANEL = HERE.parent / "fixtures/inputs.tsv"
COMMIT = "aa04cda61605377f0bc1ea12c167d45aa9ebe0d0"
PANEL_SHA = "eee8dec5898477b44a2633613aa870e8bf559ae173e924c7d5631ef75701367f"
GMP = Path("/opt/homebrew/opt/gmp")


def sha(path):
    with path.open("rb") as f:
        hashobj = sha256()
        while block := f.read(1 << 20):
            hashobj.update(block)
        return hashobj.hexdigest()


def main():
    assert sha(PANEL) == PANEL_SHA
    OUT.mkdir(exist_ok=True)
    with PANEL.open() as f:
        moduli = [int(r["n_hex"], 16) for r in csv.DictReader(f, delimiter="\t")]
    assert len(set(moduli)) == len(moduli) == 24
    header = ["static const uint64_t holdout[][4] = {"]
    for n in moduli:
        words = [f"UINT64_C({n >> (i*64) & ((1<<64)-1)})" for i in range(4)]
        header.append("{" + ", ".join(words) + "},")
    (OUT / "holdout.h").write_text("\n".join([*header, "};", ""]))
    includes = [".", "include", "arith/limb", "ms_include", "top/aprcl", "top/cmdParser", "top",
                "factor/gmp-ecm", "ytools", "ysieve", "aprcl", "gnfs", "gnfs/poly",
                "gnfs/poly/stage1", "factor/avx-ecm", "factor/kmpqs", "factor", "factor/qs/qs_demo"]
    cmd = ["clang", "-std=gnu11", "-O2", "-DNDEBUG", "-D_DARWIN_C_SOURCE", "-DHAVE_CPU_HASHTABLE",
           "-DUSE_NFS", "-DVBITS=64", "-dynamiclib", "-Wl,-exported_symbol,_parallel_factor",
           "-Wl,-dead_strip", "-I" + str(OUT), "-I" + str(GMP/"include"), *["-I" + i for i in includes],
           str(HERE / "fixture.c"), *["factor/qs/qs_demo/" + name + ".o" for name in ("siqs_demo", "cmdOptions", "calc")],
           "-L.", "-lysiqs", "-lmsieve", "-L" + str(GMP/"lib"), "-lgmp", "-lpthread", "-lm", "-ldl",
           "-o", str(OUT/"retained.dylib")]
    subprocess.run(cmd, cwd=SOURCE, check=True)
    paths = [HERE/"protocol.md", HERE/"fixture.c", HERE/"prepare.py", PANEL, OUT/"holdout.h", OUT/"retained.dylib",
             GMP/"lib/libgmp.dylib", SOURCE/"Makefile", SOURCE/"libysiqs.a", SOURCE/"libmsieve.a", SOURCE/"siqs_demo",
             SOURCE/"factor/qs/qs_demo/siqs_demo.c", SOURCE/"factor/qs/qs_demo/cmdOptions.c",
             SOURCE/"factor/qs/qs_demo/calc.c", SOURCE/"factor/qs/SIQS.c", SOURCE/"ytools/threadpool.c",
             SOURCE/"factor/factor_common.c", SOURCE/"upstream.tar.gz"]
    report = dict(source_commit=COMMIT, compile_wrapper=cmd, files={str(p):sha(p) for p in paths})
    (HERE/"build.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__ == "__main__":
    main()
