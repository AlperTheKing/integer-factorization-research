"""Link the unmodified portable Msieve archive to the common complete A4 driver."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD=BASE / "reference104/mainline_moment"
REF=Path("/private/tmp/qs-mainline-msieve/msieve-build.json")
SRC=Path("/private/tmp/qs-msieve153-source/msieve-1.53")
OUT=Path("/private/tmp/factor-power-dispatch/stock_tifa/msieve_general")
def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def main():
    previous=json.loads(REF.read_text())
    archive=SRC/"libmsieve.a"
    assert digest(archive)==previous["static_archive"] and digest(OLD/"msieve.c")==previous["adapter"]
    base=BASE/"power_dispatch/tifa_build.json"
    receipt=json.loads(base.read_text())
    cmd=receipt["command"].copy()
    backend=next(i for i,v in enumerate(cmd) if v.endswith("/tifa_backend.c"))
    source=HERE/"msieve_full.c"
    OUT.mkdir(exist_ok=True,parents=True)
    obj=OUT/"msieve_backend.o"
    native=["clang","-O3","-std=gnu11","-DNDEBUG","-fno-vectorize","-fno-slp-vectorize",
            "-I"+str(SRC/"include"),"-I"+str(BASE/"power_decomposition"),
            "-I/opt/homebrew/opt/gmp/include","-c",str(source),"-o",str(obj)]
    subprocess.run(native,check=True)
    cmd[backend]=str(obj)
    cmd[cmd.index(receipt["archive"])]=str(archive)
    cmd[cmd.index("-o"):cmd.index("-o")]=["-lz","-lm","-lpthread"]
    cmd[-1]=str(OUT/"driver")
    subprocess.run(cmd,check=True)
    files=(archive,source,Path(__file__),base,REF,SRC/"include/msieve.h",obj,OUT/"driver")
    (HERE/"msieve_build.json").write_text(json.dumps(dict(commands=[native,cmd],
          sha256={str(p):digest(p) for p in files},archive_origin=previous["source_origin"]),indent=2)+"\n")
    print(cmd[-1])
if __name__=="__main__": main()
