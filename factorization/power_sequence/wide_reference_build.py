"""Build independent stock probes for the larger bounded-cofactor comparison."""
import argparse
import json
from pathlib import Path
import platform
import subprocess

from sequence_build import HERE, PREVIOUS, digest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("/tmp").resolve()/"factor-power-sequence")
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    native=json.loads((PREVIOUS/"classical_build.json").read_text())
    flags=[x for x in native["command"] if x.startswith(("-I","-L"))]
    darwin=platform.system()=="Darwin"
    ext="dylib" if darwin else "so"
    common=["clang","-O3","-std=c11","-fno-vectorize","-fno-slp-vectorize","-Wall","-Wextra","-Werror",
            "-dynamiclib" if darwin else "-shared","-fPIC",*flags]
    stock=Path(native["command"][-1])
    if digest(stock)!=native["sha256"][stock.name]:
        raise ValueError("the pinned Brent library differs from its receipt")
    commands=[]
    files=[Path(__file__),stock]
    for common_name,source_name in (("libwide_ref","wide_reference.c"),("libwide_batch","wide_batch.c")):
        source=HERE/source_name
        files.append(source)
        for suffix,bits in (("",28),("_check16",16)):
            binary=out/f"{common_name}{suffix}.{ext}"
            cmd=[*common,f"-DWIDE_TRIAL_BITS={bits}","-DWIDE_CLASSICAL_DEFAULT="+json.dumps(str(stock)),
                 str(source),"-lflint","-lgmp","-lpthread",*([] if darwin else ["-ldl"]),"-o",str(binary)]
            subprocess.run(cmd,check=True)
            commands.append(cmd);files.append(binary)
    manifest=dict(commands=commands,sha256={f.name:digest(f) for f in files},
                  stock_manifest_sha256=digest(PREVIOUS/"classical_build.json"))
    (HERE/"wide_reference_build.json").write_text(json.dumps(manifest,indent=2)+"\n")
    for cmd in commands:
        print(cmd[-1],digest(Path(cmd[-1])))


if __name__=="__main__":
    main()
