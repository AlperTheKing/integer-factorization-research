"""Build the fixture adapter against an existing stock TIFA 0.5.1 native build."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--src", type=Path, required=True, help="stock TIFA source tree")
parser.add_argument("--build", type=Path, required=True, help="TIFA CMake build tree")
parser.add_argument("--gmp", type=Path, required=True, help="installed GMP prefix")
parser.add_argument("--out", type=Path, required=True)
args = parser.parse_args()

src, build, gmp = args.src.resolve(), args.build.resolve(), args.gmp.resolve()
bridge = Path(__file__).with_name("tifa_pair.c").resolve()
library = build / "lib/libtifa.0.5.1.dylib"
include_dirs = [build, gmp / "include", *(src / "lib" / name / "include"
                                          for name in ("algo", "data", "utils"))]
args.out.parent.mkdir(parents=True, exist_ok=True)
command = ["clang", "-dynamiclib", "-std=c99", "-O3",
           *(f"-I{path}" for path in include_dirs), str(bridge), str(library),
           f"-Wl,-rpath,{library.parent}", f"-L{gmp / 'lib'}", "-lgmp",
           "-o", str(args.out)]
subprocess.run(command, check=True)
print(json.dumps({"command": command,
                  "sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                             for path in (library, bridge, args.out, build / "tifa_config.h")}},
                 indent=2))
