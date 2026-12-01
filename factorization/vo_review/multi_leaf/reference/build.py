"""Build fixture-only adapters for the existing single-worker implementations on macOS."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
FIXTURES = HERE.parent / "inputs.tsv"
PINS = {"vo_siqs208.c": "ce51ed51f7675de755d9bd48952fa40f1c81b2c80da5251acee6d3d3edbc1c8b",
        "vo_siqs128.c": "05d3c82c6acda36401aa772d2aa1000aca8f605340ff77c9ccfbb9178d05e2e4",
        "vo_factor.c": "a0631596856c746ced564c5225698092b4fc1b0226447ee369d0708dda746058",
        "inputs.tsv": "9000bccea26a8d88a306ac59a95d73c2a8ce52ac59237d6095f225947bcbba65"}
MS_REV = "9aae19efead320e4848464997c29c5fea3baaef4"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("out", "vo", "ms", "tifa-src", "tifa-build", "flint", "gmp"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--panel", choices=("original","confirmation"), default="original")
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fixtures = FIXTURES if a.panel == "original" else HERE.parent/"confirm"/"inputs.tsv"
    expected = PINS["inputs.tsv"] if a.panel == "original" else "7067877bc36f4e0a72edb2c0a17c281a1a8ef122503b2a11caf10c6d11940bea"
    if digest(fixtures) != expected:
        raise ValueError("unexpected fixture manifest")
    for f in [a.vo / name for name in PINS if name != "inputs.tsv"]:
        if digest(f) != PINS[f.name]:
            raise ValueError(f"source mismatch: {f.name}")
    if subprocess.check_output(["git","-C",a.ms,"rev-parse","HEAD"], text=True).strip() != MS_REV:
        raise ValueError("msiqs revision mismatch")
    subprocess.run(["git", "-C", a.ms, "diff", "--quiet", "HEAD", "--", "*.c", "*.h"], check=True)
    with fixtures.open() as f:
        cases = list(csv.DictReader(f, delimiter="\t"))
    if [int(r["idx"]) for r in cases] != list(range(24)):
        raise ValueError("unexpected fixture indices")
    header = ["#define FIXTURE_COUNT 24", "static const uint64_t fixtures[FIXTURE_COUNT][4] = {"]
    for row in cases:
        n = int(row["n"])
        words = [f"UINT64_C({(n >> (64*j)) & (2**64-1)})" for j in range(4)]
        header.append("    {" + ", ".join(words) + "},")
    (out / "fixtures.h").write_text("\n".join(header+["};",""]))
    bridge = HERE / "bridge.c"
    common = ["clang","-dynamiclib","-O3","-DNDEBUG",f"-I{out}",str(bridge)]
    gmp = [f"-I{a.gmp/'include'}",f"-L{a.gmp/'lib'}","-lgmp"]
    vo = ["-DREF_VO",f"-I{a.vo}",str(a.vo/"vo_siqs128.c"),str(a.vo/"vo_siqs208.c"),"-lm"]
    tifa_lib = a.tifa_build / "lib/libtifa.0.5.1.dylib"
    flint_lib = a.flint / "lib/libflint.dylib"
    flags = {"vo_default": vo, "vo_scalar": [*vo,"-fno-vectorize","-fno-slp-vectorize"],
             "msiqs": ["-march=native","-falign-loops=32","-UPSIQS",f"-I{a.ms}",
                       *[str(a.ms / (s + ".c")) for s in ("siqs","lanczos","pr32_iter","tinyecm64")],*gmp,"-lm"],
             "flint": ["-DREF_FLINT",f"-I{a.flint/'include'}",f"-L{a.flint/'lib'}",
                       f"-Wl,-rpath,{flint_lib.resolve().parent}","-lflint"],
             "tifa": ["-DREF_TIFA",f"-I{a.tifa_build}",
                      *[f"-I{a.tifa_src/'lib'/d/'include'}" for d in ("algo","data","utils")],
                      str(tifa_lib),f"-Wl,-rpath,{tifa_lib.resolve().parent}",*gmp]}
    hashes = {f.name: digest(f) for f in [fixtures,bridge,tifa_lib,flint_lib,a.gmp/"lib/libgmp.dylib",
                                           *(a.vo/x for x in PINS if x != "inputs.tsv")]}
    for name, args in flags.items():
        lib = out / (name+".dylib")
        subprocess.run(common + args + ["-o", str(lib)], check=True)
        hashes[lib.name] = digest(lib)
    print(json.dumps({"compiler":subprocess.check_output(["clang","--version"],text=True).splitlines()[0],
                      "msiqs_revision":MS_REV,"sha256":hashes},indent=2))


if __name__ == "__main__":
    main()
