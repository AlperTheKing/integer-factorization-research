"""Embed the measured A4 v2 program in resident scalar factor checkers."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVISION = "c2f7a3f89502dad6950535a50326cb00618bf7d9"
V2 = Path("speedup/anchor4/v2")
PINS = {
    V2 / "a4v2.c": "805b098077f7a8a2de7b4630105233f1c1fee938dba2dda0465b63b5a338db83",
    V2 / "primes_gap.h": "4065aca97c27b601123e4a58ce5ee5d813d0e4d39a6bd087605dc09068b740a3",
    Path("grhprime/notes/frobenius/sqft3_fast.c"): "d978dd0340c40b111fdcde67d27b85cb22db657cff2dfd079a3635f4817a8151",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("primality", "gmp", "out"):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    if sys.platform == "darwin":
        library = "liba4pair.dylib"
        shared = ["-dynamiclib", "-Wl,-install_name,@rpath/" + library]
    elif sys.platform.startswith("linux"):
        library = "liba4pair.so"
        shared = ["-D_GNU_SOURCE", "-fPIC", "-shared", "-Wl,-soname," + library]
    else:
        parser.error("this shared-library build supports macOS and Linux")
    args.out.mkdir(exist_ok=True, parents=True)
    for rel, sha in PINS.items():
        src = args.primality / rel
        assert digest(src) == sha, src
        dst = args.out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    embedded = args.out / V2 / "a4v2.c"
    body = embedded.read_text()
    for before, after in [
        ("static int a4_prime_first = 0;", "static int a4_prime_first = 1;"),
        ('static const char *a4_why = "";', 'static _Thread_local const char *a4_why = "";'),
    ]:
        assert body.count(before) == 1
        body = body.replace(before, after)
    embedded.write_text(body)
    output = args.out / library
    command = ["clang", "-O3", "-std=c11", "-fno-vectorize", "-fno-slp-vectorize",
               "-fvisibility=hidden", *shared,
               "-I" + str(args.out / V2), "-I" + str(args.gmp / "include"),
               str(HERE / "a4_bridge.c"), "-L" + str(args.gmp / "lib"), "-lgmp", "-lm",
               "-o", str(output)]
    subprocess.run(command, check=True)
    (args.out / "a4-build.json").write_text(json.dumps(dict(
        revision=REVISION, input_hashes={str(p): sha for p, sha in PINS.items()},
        embedded_sha256=digest(embedded), bridge_sha256=digest(HERE / "a4_bridge.c"),
        library_sha256=digest(output), command=command), indent=2) + "\n")


if __name__ == "__main__":
    main()
