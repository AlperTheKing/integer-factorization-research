"""Build the independent post-Brent substitution adapter with the frozen POSIX loader."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess

from sequence_build import HERE, digest


def main():
    suffix = "dylib" if platform.system() == "Darwin" else "so"
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("/tmp").resolve()/"factor-power-sequence")
    parser.add_argument("--stock",action="store_true",help="Use the stock residual-Brent provider by default")
    parser.add_argument("--refine",type=Path,help="Override the default refinement library")
    parser.add_argument("--gmp-lib", type=Path, default=Path("/opt/homebrew/opt/gmp/lib"))
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    old=json.loads((HERE/"sequence_build.json").read_text())
    providers={k:Path(v) for k,v in old["providers"].items()}
    source=HERE/"sequence.rs"
    for path in (source,*providers.values()):
        if digest(path)!=old["sha256"][path.name]:
            raise ValueError(f"frozen component differs: {path}")
    anchor="struct Stages {"
    parts=source.read_text().split(anchor)
    if len(parts)!=2:
        raise ValueError("unable to identify frozen library loader")
    candidate=HERE/"refined.rs"
    merged=out/"refined_provider.rs"
    merged.write_text(parts[0]+candidate.read_text())
    name="refined_stock" if args.stock else "refined"
    target=out/("lib"+name+"."+suffix)
    default=(out/("libresidual_brent."+suffix) if args.stock else
             Path("/tmp").resolve()/"power-sequence"/("libvaluation."+suffix))
    providers["refine"]=(args.refine or default).resolve()
    env={**os.environ,**{"SEQUENCE_DEFAULT_"+k.upper():str(v) for k,v in providers.items()}}
    cmd=["rustc","--edition=2021","--crate-type=cdylib","-C","opt-level=3","-C","panic=abort",
         "-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp",
         "-L","native="+str(args.gmp_lib),str(merged),"-o",str(target)]
    subprocess.run(cmd,env=env,check=True)
    files=(Path(__file__),HERE/"sequence.rs",candidate,merged,target,*providers.values())
    report=dict(command=cmd,compiler=old["compiler"],providers={k:str(v) for k,v in providers.items()},
                sha256={p.name:digest(p) for p in files})
    (HERE/(name+"_build.json")).write_text(json.dumps(report,indent=2)+"\n")
    print(target,report["sha256"][target.name])


if __name__=="__main__":
    main()
