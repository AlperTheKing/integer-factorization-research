"""Compile the scalar Rust order test and its FLINT bridge on macOS."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

here=Path(__file__).resolve().parent
args=argparse.ArgumentParser(description=__doc__)
for item in ("flint","gmp","out"):
    args.add_argument(item,type=lambda s: Path(s).resolve())
a=args.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
obj=a.out/"proof_bridge.o"
lib=a.out/"libpairproof.dylib"
commands=[
    ["clang","-std=c11","-O3","-fno-vectorize","-fno-slp-vectorize","-I"+str(a.flint/"include"),
     "-I"+str(a.gmp/"include"),"-c",here/"proof_bridge.c","-o",obj],
    ["rustc","--edition=2021","--crate-type=cdylib","-C","opt-level=3","-C","panic=abort",
     "-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp",here/"proof.rs",
     "-C","link-arg="+str(obj),"-L","native="+str(a.flint/"lib"),"-l","flint",
     "-C","link-arg=-Wl,-install_name,@rpath/libpairproof.dylib",
     "-C","link-arg=-Wl,-rpath,"+str(a.flint/"lib"),"-o",lib],
]
for command in commands: subprocess.run(command,check=True)
meta={"commands":[list(map(str,c)) for c in commands],
      "hashes":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
      (here/"proof.rs",here/"proof_bridge.c",here/"proof_build.py",a.flint/"lib/libflint.dylib",lib)}}
(a.out/"proof_build.json").write_text(json.dumps(meta,indent=2)+"\n")
