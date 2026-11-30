"""Build the complete-output, capped-small-divisor solver for wider synthetic products."""
import argparse
import json
from pathlib import Path
import subprocess
from solver_build import HERE,sha


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("flint","pari","gmp","mpfr","out"):
        ap.add_argument(name,type=lambda s:Path(s).resolve())
    a=ap.parse_args()
    a.out.mkdir(exist_ok=True)
    cc=["clang","-std=c11","-O3","-fno-vectorize","-fno-slp-vectorize",
        *["-I"+str(prefix/"include") for prefix in (a.flint,a.pari,a.gmp,a.mpfr)]]
    commands=[];objects=[]
    for src in ("wide_native","wide_pari"):
        obj=a.out/(src+".o")
        commands.append([*cc,"-c",str(HERE/(src+".c")),"-o",str(obj)])
        objects.append(obj)
    pari=a.pari/"lib/libpari.a"
    recorded=json.loads((HERE.parent/"race_extra-build.json").read_text())["sha256"]["libpari.a"]
    assert sha(pari)==recorded
    exe=a.out/"runner"
    cmd=["rustc","--edition=2021","-C","opt-level=3","-C","panic=abort",
         "-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp",
         str(HERE/"wide.rs"),*["-Clink-arg="+str(o) for o in [*objects,pari]]]
    for d in (a.flint/"lib",a.gmp/"lib"):
        cmd+=["-L","native="+str(d),"-Clink-arg=-Wl,-rpath,"+str(d)]
    cmd+=["-l","dylib=flint","-l","dylib=gmp","-o",str(exe)]
    commands.append(cmd)
    for command in commands: subprocess.run(command,check=True)
    files=[HERE/p for p in ("wide.rs","wide_pari.c","wide_native.c","wide_build.py","solver_build.py")]
    files.extend([a.flint/"lib/libflint.dylib",pari,a.gmp/"lib/libgmp.dylib",exe])
    (a.out/"wide-build.json").write_text(json.dumps(dict(commands=commands,
        sha256={str(f):sha(f) for f in files}),indent=2)+"\n")


if __name__=="__main__":
    main()
