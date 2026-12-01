"""Build the single-worker stock adapters for the 60 matched fixture indices."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parents[1] / "multi_leaf" / "reference"
INPUTS = HERE.parent / "inputs.tsv"
MANIFEST = "c83379aa2aaa7b78cf1748af2e5291f8db2700ce14793aa1e3b0fdda605d4bef"
A4 = "53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae"
ARMS = ("vo_default", "msiqs", "tifa", "flint")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("out", "vo", "ms", "tifa-src", "tifa-build", "flint", "gmp", "a4"):
        p.add_argument("--" + flag, required=True, type=Path)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    earlier = json.loads((PREVIOUS / "build.json").read_text())
    source = {n: a.vo / n for n in ("vo_siqs128.c", "vo_siqs208.c", "vo_factor.c")}
    tifa = a.tifa_build / "lib/libtifa.0.5.1.dylib"
    flint = a.flint / "lib/libflint.dylib"
    gmp = a.gmp / "lib/libgmp.dylib"
    pinned = [*source.values(), tifa, flint, gmp, PREVIOUS / "bridge.c"]
    if any(digest(f) != earlier["sha256"][f.name] for f in pinned):
        raise ValueError("upstream source, shared adapter or library differs")
    if digest(INPUTS) != MANIFEST or digest(a.a4) != A4:
        raise ValueError("fixture table or leaf checker differs")
    version = subprocess.check_output(["git", "-C", a.ms, "rev-parse", "HEAD"], text=True).strip()
    if version != earlier["msiqs_revision"]:
        raise ValueError("msiqs revision differs")
    subprocess.run(["git", "-C", a.ms, "diff", "--quiet", "HEAD", "--", "*.c", "*.h"], check=True)
    with INPUTS.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    if [int(r["idx"]) for r in rows] != list(range(60)):
        raise ValueError("fixture count or indices differ")
    lines = ["#define FIXTURE_COUNT 60", "static const uint64_t fixtures[FIXTURE_COUNT][4] = {"]
    for r in rows:
        n = int(r["n"])
        words = [f"UINT64_C({(n >> (64 * j)) & (2**64 - 1)})" for j in range(4)]
        lines.append("    {" + ", ".join(words) + "},")
    (out / "fixtures.h").write_text("\n".join(lines + ["};", ""]))
    common = ["clang", "-dynamiclib", "-O3", "-DNDEBUG", f"-I{out}", str(HERE / "bridge.c")]
    gmp_flags = [f"-I{a.gmp / 'include'}", f"-L{a.gmp / 'lib'}", "-lgmp"]
    flags = {
        "vo_default": ["-DREF_VO", f"-I{a.vo}", str(source["vo_siqs128.c"]), str(source["vo_siqs208.c"]), "-lm"],
        "msiqs": ["-march=native", "-falign-loops=32", "-UPSIQS", f"-I{a.ms}",
                  *[str(a.ms / (s + ".c")) for s in ("siqs", "lanczos", "pr32_iter", "tinyecm64")],
                  *gmp_flags, "-lm"],
        "tifa": ["-DREF_TIFA", f"-I{a.tifa_build}",
                 *[f"-I{a.tifa_src / 'lib' / d / 'include'}" for d in ("algo", "data", "utils")],
                 str(tifa), f"-Wl,-rpath,{tifa.resolve().parent}", *gmp_flags],
        "flint": ["-DREF_FLINT", f"-I{a.flint / 'include'}", f"-L{a.flint / 'lib'}",
                  f"-Wl,-rpath,{flint.resolve().parent}", "-lflint"],
    }
    hashes = {f.name: digest(f) for f in [INPUTS, *pinned, a.a4, out / "fixtures.h"]}
    hashes["matched_bridge.c"] = digest(HERE / "bridge.c")
    for arm in ARMS:
        lib = out / (arm + ".dylib")
        subprocess.run(common + flags[arm] + ["-o", str(lib)], check=True)
        hashes[lib.name] = digest(lib)
    print(json.dumps({"compiler": earlier["compiler"], "msiqs_revision": version, "sha256": hashes,
                      "actual_compiler": subprocess.check_output(["clang", "--version"], text=True).splitlines()[0]},
                     indent=2))


if __name__ == "__main__":
    main()
