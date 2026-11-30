"""Build the LP64-GMP residue parity compressor outside the repository."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
DEFAULT = Path("/private/tmp/qs-two-lp-theory-peel") if sys.platform == "darwin" else Path("/tmp/qs-two-lp-theory-peel")


def build(dest=DEFAULT):
    dest.mkdir(parents=True, exist_ok=True)
    prefix = os.getenv("GMP_PREFIX", "/opt/homebrew/opt/gmp" if sys.platform == "darwin" else "/usr")
    objects = []
    for src in (HERE.parents[1]/"tifa104"/"cofactor_gcd.c", HERE/"theory_peel_tree.c"):
        obj = dest / (src.stem + ".o")
        subprocess.run([os.getenv("CC", "cc"), "-O3", "-std=c11", "-fPIC", f"-I{prefix}/include",
                        "-c", str(src), "-o", str(obj)], check=True)
        objects.extend(["-C", f"link-arg={obj}"])
    lib = dest / ("peel.dylib" if sys.platform == "darwin" else "peel.so")
    subprocess.run([os.getenv("RUSTC", "rustc"), "--edition=2021", "--crate-type=cdylib",
                    "-C", "opt-level=3", *objects, "-L", f"native={prefix}/lib", "-l", "gmp",
                    str(HERE/"theory_peel.rs"), "-o", str(lib)], check=True)
    return lib


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=DEFAULT)
    print(build(parser.parse_args().dest.resolve()))
