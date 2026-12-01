"""Build the two frozen one-worker stock comparators for the shared fixed-index ABI."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parents[2]
INPUTS = HERE.parent / "inputs.tsv"
SHARED = REVIEW / "multi_leaf/reference"
JOIN = REVIEW / "width130/join"
MANIFEST = "3b746ca484849b205cef686f481ac2a1f1f956f6eb31a9c593be6026188d340b"


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def rows():
    if digest(INPUTS) != MANIFEST:
        raise ValueError("unexpected fixture manifest")
    with INPUTS.open() as f:
        data = list(csv.DictReader(f, delimiter="\t"))
    if [int(r["idx"]) for r in data] != list(range(len(data))):
        raise ValueError("indices are not consecutive")
    for r in data:
        p, q, n = (int(r[k]) for k in ("p","q","n"))
        if p >= q or p*q != n or p.bit_length() != 65 or q.bit_length() != 65 or n.bit_length() != 130:
            raise ValueError(("invalid balanced input",r))
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("out","ms","gmp","tifa-src","tifa-build"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    stock = json.loads((JOIN/"bench/build.json").read_text())
    pinned = stock["sha256"]
    tifa = args.tifa_build/"lib/libtifa.0.5.2.dylib"
    release = json.loads((JOIN/"native/release052.json").read_text())
    bridge = SHARED/"bridge.c"
    gmp = args.gmp/"lib/libgmp.dylib"
    if digest(bridge) != pinned[bridge.name] or digest(gmp) != pinned[gmp.name] or digest(tifa) != release["sources"][tifa.name]:
        raise ValueError("pinned native dependency changed")
    rev = subprocess.check_output(["git","-C",args.ms,"rev-parse","HEAD"],text=True).strip()
    if rev != stock["msiqs_revision"]:
        raise ValueError("msiqs revision changed")
    subprocess.run(["git","-C",args.ms,"diff","--quiet","HEAD","--","*.c","*.h"],check=True)
    cases = rows()
    header = out/"fixtures.h"
    lines = [f"#define FIXTURE_COUNT {len(cases)}","static const uint64_t fixtures[FIXTURE_COUNT][4] = {"]
    for r in cases:
        n = int(r["n"])
        words = [f"UINT64_C({n >> (64*i) & (2**64-1)})" for i in range(4)]
        lines.append("    {" + ", ".join(words) + "},")
    header.write_text("\n".join(lines + ["};",""]))
    deps = [f"-I{args.gmp/'include'}",gmp,"-lm"]
    variants = {
        "msiqs": ["-march=native","-falign-loops=32","-UPSIQS",f"-I{args.ms}",
                  *[args.ms/(name+".c") for name in ("siqs","lanczos","pr32_iter","tinyecm64")],*deps],
        "tifa052": ["-DREF_TIFA",f"-I{args.tifa_build}",*[f"-I{args.tifa_src/'lib'/k/'include'}" for k in ("algo","data","utils")],
                    tifa, f"-Wl,-rpath,{tifa.resolve().parent}",*deps],
    }
    libraries = {}
    for name, flags in variants.items():
        lib = out/(name+".dylib")
        subprocess.run(["clang","-dynamiclib","-O3","-DNDEBUG",f"-I{out}",bridge,*flags,"-o",lib],check=True)
        libraries[lib.name] = digest(lib)
    print(json.dumps({"compiler":subprocess.check_output(["clang","--version"],text=True).splitlines()[0],
          "msiqs_revision":rev, "sources":{p.name:digest(p) for p in (INPUTS, header, bridge, gmp, tifa)},
          "a4_sha256":pinned["liba4pair.dylib"],"libraries":libraries},indent=2))


if __name__ == "__main__":
    main()
