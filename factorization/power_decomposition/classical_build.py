"""Build the two stock-library probes with scalar host adapter settings."""
from pathlib import Path
import json
import subprocess
from driver_build import digest, HERE
OUT=Path("/private/tmp/factor-power-classical")
LIB=OUT/"libclassical.dylib"

if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    original=json.loads((HERE/"driver_build.json").read_text())
    flags=[arg for arg in original["command"] if arg.startswith(("-I","-L"))]
    cmd=["clang","-O3","-std=c11","-fno-vectorize","-fno-slp-vectorize","-Wall","-Wextra","-Werror",
         "-dynamiclib",*flags,str(HERE/"classical.c"),"-lflint","-lgmp","-o",str(LIB)]
    subprocess.run(cmd,check=True)
    (HERE/"classical_build.json").write_text(json.dumps(dict(command=cmd,
        sha256={p.name:digest(p) for p in (HERE/"classical.c",Path(__file__),LIB)}),indent=2)+"\n")
