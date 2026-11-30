"""Build the shared scalar runner for the factor-pair certificate comparison."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("native", "references", "flint", "pari", "gmp", "mpfr", "out"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    a = cli.parse_args()
    a.out.mkdir(exist_ok=True)
    native_lib = a.native / "libracenative.dylib"
    refs = [a.references / f"{name}.dylib" for name in ("stock","retained","msiqs")]
    baseline = json.loads((HERE.parent/"race-freeze.json").read_text())["hashes"]
    for lib in [native_lib,*refs]:
        assert any(Path(p).name==lib.name and h==sha(lib) for p,h in baseline.items()), lib
    pari_lib = a.pari/"lib/libpari.a"
    prior = json.loads((HERE.parent/"race_extra-build.json").read_text())
    assert sha(pari_lib)==prior["sha256"]["libpari.a"]
    rustflags = ["-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp"]
    cmd_cc = ["clang","-std=c11","-O3","-fno-vectorize","-fno-slp-vectorize",
              *["-I"+str(prefix/"include") for prefix in (a.flint,a.pari,a.gmp,a.mpfr)]]
    commands=[]
    objects=[]
    for name in ("solver_pari", "solver_native"):
        out=a.out/(name+".o")
        cmd=[*cmd_cc,"-c",str(HERE/(name+".c")),"-o",str(out)]
        subprocess.run(cmd,check=True)
        commands.append(cmd)
        objects.append(out)
    exe=a.out/"runner"
    cmd=["rustc","--edition=2021","-C","opt-level=3","-C","panic=abort",*rustflags,
         str(HERE/"solver.rs"),*["-Clink-arg="+str(o) for o in objects],
         "-Clink-arg="+str(pari_lib)]
    for libdir in (a.native,a.flint/"lib",a.gmp/"lib"):
        cmd+=["-L","native="+str(libdir),"-Clink-arg=-Wl,-rpath,"+str(libdir)]
    cmd+=["-l","dylib=flint","-l","dylib=gmp","-o",str(exe)]
    subprocess.run(cmd,check=True)
    commands.append(cmd)
    inputs=[HERE/n for n in ("solver_build.py","solver_native.c","solver_pari.c","solver.rs")]
    files=[*inputs,exe,native_lib,*refs,pari_lib,a.flint/"lib/libflint.dylib",a.gmp/"lib/libgmp.dylib"]
    meta=dict(commands=commands,sha256={str(p):sha(p) for p in files},
              rustc=subprocess.check_output(["rustc","--version"],text=True).strip())
    (a.out/"solver-build.json").write_text(json.dumps(meta,indent=2)+"\n")


if __name__=="__main__":
    main()
