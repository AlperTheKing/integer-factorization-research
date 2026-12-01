"""Build the one-worker FLINT reference for the labelled 130-bit study."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--flint", required=True, type=Path, help="FLINT install prefix")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    prefix = args.flint.resolve()
    output = args.out.resolve()
    source = Path(__file__).resolve().with_name("flint_pair.c")
    output.parent.mkdir(exist_ok=True, parents=True)
    libdir = prefix / "lib"
    darwin = platform.system() == "Darwin"
    library = libdir / ("libflint.dylib" if darwin else "libflint.so")
    command = [
        args.cc, "-std=c11", "-O3", "-fPIC", "-dynamiclib" if darwin else "-shared",
        "-I" + str(prefix / "include"), str(source), "-L" + str(libdir),
        "-Wl,-rpath," + str(libdir), "-lflint", "-o", str(output),
    ]
    subprocess.run(command, check=True)
    print(json.dumps({
        "compiler": subprocess.check_output([args.cc, "--version"], text=True).splitlines()[0],
        "command": command,
        "sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in (source, library.resolve(), output)},
    }, indent=2))


if __name__ == "__main__":
    main()
