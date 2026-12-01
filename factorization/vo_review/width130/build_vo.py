"""Build the 130-bit fixture bridge against the externally supplied VO source."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="directory containing vo_factor.c")
    parser.add_argument("--out", type=Path, required=True, help="output directory")
    parser.add_argument("--cc", default="clang")
    args = parser.parse_args()
    source = args.source.resolve()
    bridge = Path(__file__).resolve().with_name("vo_pair.c")
    files = [source / filename for filename in
             ("vo_factor.c", "vo_siqs128.c", "vo_siqs208.c", "vo_siqs128.h", "vo_siqs208.h")]
    args.out.mkdir(parents=True, exist_ok=True)
    metadata = {"compiler": subprocess.check_output([args.cc, "--version"], text=True).splitlines()[0],
                "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [bridge, *files]},
                "libraries": {}}
    mac = sys.platform == "darwin"
    suffix = ".dylib" if mac else ".so"
    linker = ["-dynamiclib"] if mac else ["-shared", "-fPIC"]
    for mode, flags in [("scalar", ["-fno-vectorize", "-fno-slp-vectorize"]), ("default", [])]:
        output = args.out.resolve() / ("vo_full_" + mode + suffix)
        command = [args.cc, *linker, "-O3", *flags, "-DNDEBUG", "-I", str(source),
                   str(bridge), str(files[1]), str(files[2]), "-lm", "-o", str(output)]
        subprocess.run(command, check=True)
        metadata["libraries"][mode] = {"command": command,
                                      "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
