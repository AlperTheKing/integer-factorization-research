"""Build the native one-worker msiqs reference bridge from a supplied checkout."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

ap = argparse.ArgumentParser()
ap.add_argument("--source",required=True,type=Path)
ap.add_argument("--gmp",required=True,type=Path)
ap.add_argument("--out",required=True,type=Path)
args = ap.parse_args()
src, gmp = args.source.resolve(), args.gmp.resolve()
bridge = Path(__file__).resolve().with_name("ms_bridge.c")
args.out.parent.mkdir(parents=True,exist_ok=True)
inputs = [src/(s+".c") for s in ("siqs","lanczos","pr32_iter","tinyecm64")]
cmd = ["clang","-dynamiclib","-O3","-march=native","-falign-loops=32","-UPSIQS",
       "-I"+str(src),"-I"+str(gmp/"include"),str(bridge),*map(str,inputs),
       "-L"+str(gmp/"lib"),"-lgmp","-lm","-o",str(args.out)]
subprocess.run(cmd,check=True)
print(json.dumps({"files":{f.name:sha256(f.read_bytes()).hexdigest() for f in [bridge,*inputs]},
                  "library_sha256":sha256(args.out.read_bytes()).hexdigest(),
                  "compiler":subprocess.check_output(["clang","--version"],text=True).splitlines()[0]}))
