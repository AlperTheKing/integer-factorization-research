"""Build and fingerprint the complete-factorization driver on the comparison host."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
OUT = Path("/private/tmp/factor-power")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--flint", type=Path, default=Path("/private/tmp/asal-flint-dev/prefix"))
    parser.add_argument("--pari", type=Path, default=Path("/private/tmp/tifa104-pari-paired-lib"))
    parser.add_argument("--gmp", type=Path, default=Path("/opt/homebrew/opt/gmp"))
    parser.add_argument("--a4", type=Path, default=Path("/private/tmp/pairproof-a4-01/liba4pair.dylib"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cc = "clang"
    source = [HERE / "driver.c", HERE / "pari_stage.c"]
    pari_archive = args.pari / "lib/libpari.a"
    flags = [cc, "-O3", "-std=c11", "-fno-vectorize", "-fno-slp-vectorize",
             "-Wall", "-Wextra", "-Werror", "-I" + str(args.flint / "include"),
             "-I" + str(args.pari / "include"), "-I" + str(args.gmp / "include")]
    binary = args.out / "driver"
    cmd = [*flags, *map(str, source), str(pari_archive), "-L" + str(args.flint / "lib"),
           "-L" + str(args.gmp / "lib"), "-lflint", "-lgmp", "-lpthread", "-lm",
           "-o", str(binary)]
    subprocess.run(cmd, check=True)
    linked = [pari_archive, args.flint / "lib/libflint.dylib", args.gmp / "lib/libgmp.dylib"]
    files = [*source, HERE / "driver.h", HERE / "driver_build.py", binary, args.a4, *linked]
    manifest = dict(command=cmd, compiler=subprocess.check_output([cc, "--version"], text=True).strip(),
                    sha256={path.name: digest(path) for path in files})
    (HERE / "driver_build.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(binary)


if __name__ == "__main__":
    main()
