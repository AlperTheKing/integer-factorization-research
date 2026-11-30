"""Attach the scalar Rust bounded group-order test to the paired-fill complete service."""
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
STAGES=HERE.parent/"siqs_stages"
sys.path.insert(0,str(STAGES))
from build import TIFA, OUT, DISPATCH, ident, substitute

DEST=OUT/"early_stride"
SERVICE=DEST/"driver"
def main():
    DEST.mkdir(exist_ok=True,parents=True)
    combined=json.loads((STAGES/"combined_build.json").read_text())["methods"]["above"]["sha256"]
    original=json.loads((DISPATCH/"tifa_build.json").read_text())
    other=json.loads((STAGES/"external_leaf_build.json").read_text())
    archive=OUT/"combined/above/libtifa-combined.a"
    assert ident(archive)==combined[str(archive)]
    upstream=TIFA/"tifa_factor-0.5.2/lib/algo/src/tifa_factor.c"
    driver=OUT/"driver.c"
    for p in (upstream,driver): assert ident(p)==original["paths"][str(p)]
    s=upstream.read_text()
    where="static ecode_t factor_without_small_primes(mpz_array_t* const factors,\n                                           uint32_array_t* const multis,"
    s=substitute(s,where,'#include "stride.h"\n'+where)
    s=substitute(s,"    siqs_params_t params;", """    if (stride_mode && sizen>=128 && sizen<=256 && try_stride(factors,multis,n,mode))
        return mode_to_outcome[mode];
    siqs_params_t params;""")
    patched=DEST/"tifa_factor.c";patched.write_text(s)
    wrapper=DEST/"service.c"
    ds=substitute(driver.read_text(),"static int use_tifa;","static int use_tifa;\nvoid configure_stride(void);")
    ds=substitute(ds,"    if (use_tifa) uniform_tifa_setup();","    if (use_tifa) { configure_stride(); uniform_tifa_setup(); }")
    wrapper.write_text(ds)
    commands=[]
    def run(cmd):
        subprocess.run(cmd,check=True);commands.append(cmd)
    dylib=DEST/"libstride.dylib"
    run(["rustc","--edition=2021","--crate-type=cdylib","-O","-C","no-vectorize-loops","-C","no-vectorize-slp",
         "-C","target-cpu=generic","-C","panic=abort","-L","native=/opt/homebrew/opt/gmp/lib","-l","gmp","-C",
         "link-arg=-Wl,-install_name,@loader_path/"+dylib.name,str(HERE/"stride.rs"),"-o",str(dylib)])
    paths=[archive,upstream,driver,patched,wrapper,HERE/"stride.h",HERE/"stride.rs",Path(__file__),dylib]
    sample=OUT/"external_leaf/driver.o"
    for name in ("driver","checked"):
        cc=next(c.copy() for c in other["commands"] if c[-1]==str(sample))
        obj=DEST/(name+".o")
        cc[cc.index(str(OUT/"external_leaf/tifa_factor.c"))]=str(patched)
        cc[1:1]=["-I"+str(HERE)]+(["-DSTRIDE_TRACE","-include","stdio.h"] if name=="checked" else [])
        cc[-1]=str(obj)
        run(cc)
        link=original["command"].copy()
        link[link.index(str(driver))]=str(wrapper)
        link[1:1]=["-I"+str(OUT)]
        i=link.index(original["archive"])
        link[i:i+1]=[str(obj),str(dylib),str(archive)]
        link[-1]=str(DEST/name)
        run(link);paths.extend([obj,DEST/name])
    (HERE/"stride_build.json").write_text(json.dumps(dict(commands=commands,sha256={str(p):ident(p) for p in paths}),indent=2)+"\n")
    print(SERVICE)
if __name__=="__main__": main()
