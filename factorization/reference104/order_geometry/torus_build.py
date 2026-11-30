"""Compile the five scalar norm-minus-one units and record their provenance."""
import argparse
import hashlib
import json
import os
import platform
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    out = cli.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    ring = HERE.parent / "rho_shape.rs"
    original = ring.read_text()
    include = out / "torus_ring.inc.rs"
    include.write_text(original[original.index("#[derive(Clone, Copy)]"):original.index("fn walk<const")])
    lib = out / ("libtorus.dylib" if platform.system() == "Darwin" else "libtorus.so")
    src = HERE / "torus.rs"
    cmd = ["rustc","--edition=2021","--crate-type=cdylib","-C","target-cpu=generic","-C","opt-level=3",
           "-C","no-vectorize-loops","-C","no-vectorize-slp","-C","panic=abort",str(src),"-o",str(lib)]
    subprocess.run(cmd, check=True, env={**os.environ, "TORUS_RING": str(include)})
    h = {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),src,ring,include,lib)}
    (out/"torus-build.json").write_text(json.dumps(dict(command=cmd, rustc=subprocess.check_output(["rustc","-Vv"], text=True), sha256=h),indent=2)+"\n")
    print(lib)

if __name__ == "__main__":
    main()
