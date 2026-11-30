"""Build the ordered 28-bit probes against the frozen POSIX Rust loader."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
from sequence_build import HERE, digest


def unique_prefix(path, end):
    text = path.read_text()
    if text.count(end) != 1:
        raise ValueError(f"unexpected source layout in {path}")
    return text.split(end)[0]


def main():
    suffix = "dylib" if platform.system()=="Darwin" else "so"
    root=Path("/tmp").resolve()/"factor-power-sequence"
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=root)
    parser.add_argument("--broad",type=Path,default=root/("libbroad."+suffix))
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    old=json.loads((HERE/"sequence_build.json").read_text())
    refined=json.loads((HERE/"refined_build.json").read_text())
    providers={k:Path(v) for k,v in old["providers"].items()}
    base=HERE/"sequence.rs"
    adapter=HERE/"refined.rs"
    for f in (base,*providers.values()):
        if digest(f)!=old["sha256"][f.name]:
            raise ValueError(f"frozen dependency changed: {f}")
    if digest(adapter)!=refined["sha256"][adapter.name]:
        raise ValueError("frozen resolver changed")
    prefix=unique_prefix(base,"struct Stages {")
    resolver=unique_prefix(adapter,"fn refine_function()").split("fn probe_function(",1)[1]
    src=HERE/"broad_sequence.rs"
    merged=out/"broad_sequence_provider.rs"
    merged.write_text(prefix+"fn probe_function("+resolver+src.read_text().replace("//!","//",1))
    target=out/("libbroad_sequence."+suffix)
    providers["broad"]=args.broad.resolve()
    env={**os.environ,**{"SEQUENCE_DEFAULT_"+k.upper():str(v) for k,v in providers.items()}}
    cmd=["rustc","--edition=2021","--crate-type=cdylib","-C","opt-level=3","-C","panic=abort",
         "-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp",
         str(merged),"-o",str(target)]
    subprocess.run(cmd,env=env,check=True)
    files=(Path(__file__),base,adapter,src,merged,target,*providers.values())
    report=dict(command=cmd,compiler=subprocess.check_output(["rustc","-V"],text=True).strip(),
                providers={k:str(v) for k,v in providers.items()},sha256={p.name:digest(p) for p in files})
    (HERE/"broad_sequence_build.json").write_text(json.dumps(report,indent=2)+"\n")
    print(target,report["sha256"][target.name])


if __name__=="__main__":main()
