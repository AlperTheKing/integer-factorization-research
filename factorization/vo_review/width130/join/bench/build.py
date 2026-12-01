"""Build three stock, one-worker, complete native services for the fixed manifest."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
INPUTS = HERE.parent / "inputs.tsv"
MANIFEST = "7208f52b7bd0cdcad04689e1dca10c39f08d366adf110de4ddef99488c4b8088"
REVIEW = HERE.parents[2]
SHARED = REVIEW / "multi_leaf/reference"
STOCK = ("vo_default", "msiqs", "tifa")
WIDTHS = (18, 28, 38, 48, 58, 65)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixtures():
    if digest(INPUTS) != MANIFEST:
        raise ValueError("fixed manifest has changed")
    with INPUTS.open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    if [int(r["idx"]) for r in rows] != list(range(181)):
        raise ValueError("unexpected public fixture indices")
    for r in rows:
        n, p, q = (int(r[col]) for col in ("n", "p", "q"))
        if p >= q or p*q != n or p.bit_length() != int(r["width"]) or n.bit_length() != 130:
            raise ValueError(("incorrect factor label", r["idx"]))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("out", "vo", "ms", "tifa-src", "tifa-build", "gmp", "a4"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    earlier = json.loads((SHARED / "build.json").read_text())
    bridge = SHARED / "bridge.c"
    tifa = args.tifa_build / "lib/libtifa.0.5.1.dylib"
    gmp = args.gmp / "lib/libgmp.dylib"
    source = [args.vo / s for s in ("vo_siqs128.c", "vo_siqs208.c", "vo_factor.c")]
    for path in [*source, tifa, gmp, bridge]:
        if digest(path) != earlier["sha256"][path.name]:
            raise ValueError(("changed reference", path))
    a4_hash = json.loads((REVIEW / "first_factor/reference/build.json").read_text())["sha256"]["liba4pair.dylib"]
    if digest(args.a4) != a4_hash:
        raise ValueError("changed A4")
    revision = subprocess.check_output(["git", "-C", args.ms, "rev-parse", "HEAD"], text=True).strip()
    if revision != earlier["msiqs_revision"]:
        raise ValueError("changed msiqs revision")
    subprocess.run(["git", "-C", args.ms, "diff", "--quiet", "HEAD", "--", "*.c", "*.h"], check=True)
    rows = fixtures()
    header = [f"#define FIXTURE_COUNT {len(rows)}", "static const uint64_t fixtures[FIXTURE_COUNT][4] = {"]
    for row in rows:
        n = int(row["n"])
        header.append("    {" + ", ".join(f"UINT64_C({(n >> (64*i)) % 2**64})" for i in range(4)) + "},")
    table = out / "fixtures.h"
    table.write_text("\n".join(header + ["};", ""]))
    gmp_flags = [f"-I{args.gmp / 'include'}", f"-L{args.gmp / 'lib'}", "-lgmp"]
    flags = {
        "vo_default": ["-DREF_VO", f"-I{args.vo}", *source[:2], "-lm"],
        "msiqs": ["-march=native", "-falign-loops=32", "-UPSIQS", f"-I{args.ms}",
                  *[args.ms / (s+".c") for s in ("siqs", "lanczos", "pr32_iter", "tinyecm64")],
                  *gmp_flags, "-lm"],
        "tifa": ["-DREF_TIFA", f"-I{args.tifa_build}",
                 *[f"-I{args.tifa_src / 'lib' / name / 'include'}" for name in ("algo", "data", "utils")],
                 tifa, f"-Wl,-rpath,{tifa.resolve().parent}", *gmp_flags],
    }
    hashes = {path.name: digest(path) for path in [*source, tifa, gmp, bridge, args.a4, INPUTS, table]}
    for arm in STOCK:
        lib = out / (arm + ".dylib")
        subprocess.run(["clang", "-dynamiclib", "-O3", "-DNDEBUG", f"-I{out}", bridge,
                        *flags[arm], "-o", lib], check=True)
        hashes[lib.name] = digest(lib)
    version = subprocess.check_output(["clang", "--version"], text=True).splitlines()[0]
    print(json.dumps({"compiler": version, "msiqs_revision": revision, "sha256": hashes}, indent=2))


if __name__ == "__main__":
    main()
