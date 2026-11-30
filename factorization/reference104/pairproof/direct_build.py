"""Build the native certified-output controls from the same library manifest."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

here=Path(__file__).resolve().parent
cli=argparse.ArgumentParser(description=__doc__)
for key in ("solver_build","out"):
    cli.add_argument(key,type=lambda s:Path(s).resolve())
a=cli.parse_args()
a.out.mkdir(exist_ok=True)
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=json.loads((a.solver_build/"solver-build.json").read_text())
original_cc=old["commands"][0]
original_ld=old["commands"][-1]
cc=original_cc[:original_cc.index("-c")]
libraries=[Path(p) for p in old["sha256"] if p.endswith(("libpari.a","libflint.dylib","libgmp.dylib"))]
for lib in libraries:
    assert digest(lib)==old["sha256"][str(lib)],lib
sources=[here/name for name in ("solver_pari.c","solver_native.c","direct_policy.c")]
objects=[a.out/(p.stem+".o") for p in sources]
commands=[[*cc,"-c",src,"-o",obj] for src,obj in zip(sources,objects)]
out=a.out/"runner"
ld=original_ld[:original_ld.index(next(p for p in original_ld if p.endswith("/solver.rs")))]
ld+=[here/"direct.rs",*["-Clink-arg="+str(obj) for obj in objects]]
for lib in libraries:
    if lib.name=="libpari.a": ld.append("-Clink-arg="+str(lib))
    else: ld+=["-L","native="+str(lib.parent),"-Clink-arg=-Wl,-rpath,"+str(lib.parent),
               "-l","dylib="+lib.stem.removeprefix("lib")]
commands.append([*ld,"-o",out])
for c in commands: subprocess.run(c,check=True)
files=[*sources,here/"direct.rs",Path(__file__),*libraries,out]
(a.out/"direct-build.json").write_text(json.dumps({
    "commands":[list(map(str,c)) for c in commands],
    "sha256":{p.name:digest(p) for p in files},
},indent=2)+"\n")
