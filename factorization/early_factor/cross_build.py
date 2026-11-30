"""Overlay two orthogonal, previously validated stage choices on one complete service."""
import json
import shutil
import subprocess
from pathlib import Path
from native_build import HERE,DEST as NATIVE,STAGES,OUT,ident,substitute

SELECT=HERE.parent/"siqs_selection"
MAIN=OUT/"siqs_selection_main"
LEAF=OUT/"external_leaf"
DEST=OUT/"early_cross"

def main():
    a=json.loads((HERE/"native_build.json").read_text())
    b=json.loads((SELECT/"mainline_build.json").read_text())
    hashes=a["sha256"]|b["sha256"]
    source=NATIVE/"tifa_factor.c";original_driver=NATIVE/"service.c"
    mode=NATIVE/"mode.o";weak=LEAF/"external_leaf.o";gate=MAIN/"mainline.o"
    glue=MAIN/"provider_leaf.h"
    providers=[MAIN/"libupstream_siqs.dylib",MAIN/"libq9_siqs.dylib"]
    siblings=[NATIVE/"libearly_gmpecm.dylib",*providers,
              *[MAIN/n for n in ("libdeferred.dylib","libfamily_roots.dylib","librust_quarter.dylib")]]
    files={source,original_driver,mode,weak,gate,glue,SELECT/"mainline.h",*siblings,
           *(NATIVE/(name+"-ecm_schedule.o") for name in ("driver","checked"))}
    for p in files: assert ident(p)==hashes[str(p)]
    DEST.mkdir(exist_ok=True,parents=True)
    for p in siblings:
        target=DEST/p.name
        shutil.copyfile(p,target);assert ident(p)==ident(target);files.add(target)
    tgt=DEST/"cross_dispatch.c"
    s=source.read_text()
    marker="static ecode_t factor_without_small_primes(mpz_array_t* const factors,\n                                           uint32_array_t* const multis,"
    s=substitute(s,marker,'#include "cross.h"\n'+marker)
    s=substitute(s,"    siqs_params_t params;","""    if (cross_finish(factors,multis,n,mode)) return mode_to_outcome[mode];
    siqs_params_t params;""")
    tgt.write_text(s)
    driver=DEST/"service.c"
    d=substitute(original_driver.read_text(),"extern void early_setup(void);","extern void early_setup(void);\nextern void cross_setup(void);")
    driver.write_text(substitute(d,"{ early_setup(); uniform_tifa_setup(); }","{ early_setup(); cross_setup(); uniform_tifa_setup(); }"))
    files.update([Path(__file__),HERE/"cross.h",HERE/"cross_check_fixture.c",HERE/"native_build.json",
                  SELECT/"mainline_build.json",tgt,driver])
    commands=[]
    def run(cmd):
        cmd=[str(x) for x in cmd]
        subprocess.run(cmd,check=True);commands.append(cmd)
    for name in ("driver","checked","nosplit"):
        prev="driver" if name=="driver" else "checked"
        old=NATIVE/(prev+"-tifa_factor.o")
        cc=next(x[:] for x in a["commands"] if x[-1]==str(old))
        cc[cc.index(str(source))]=str(tgt)
        cc[1:1]=["-I"+str(MAIN),"-I"+str(SELECT)]
        if name!="driver": cc[1:1]=["-DEXTERNAL_LEAF_CHECK"]
        if name=="nosplit": cc[1:1]=["-DCROSS_NO_SPLIT_TEST"]
        obj=DEST/(name+".o");cc[-1]=str(obj)
        run(cc)
        link=next(x[:] for x in a["commands"] if x[-1]==str(NATIVE/prev))
        link[link.index(str(original_driver))]=str(driver)
        link[link.index(str(NATIVE/"libearly_gmpecm.dylib"))]=str(DEST/"libearly_gmpecm.dylib")
        other=[obj,weak,gate]
        if name=="nosplit":other+=[HERE/"cross_check_fixture.c"]
        else:other+=[DEST/p.name for p in providers]
        pos=link.index(str(old));link[pos:pos+1]=other
        out=DEST/name;link[-1]=out
        run(link)
        files.update([obj,out])
        files.update(Path(v) for v in link if str(v).endswith(".a"))
    info=dict(env={"EARLY_FACTOR_MODE":["stock","ecm"],"EARLY_TERMINAL":["paired","q9"]},
              commands=commands,sha256={str(p):ident(p) for p in sorted(files)})
    (HERE/"cross_build.json").write_text(json.dumps(info,indent=2)+"\n")
    print(DEST/"driver",ident(DEST/"driver"))

if __name__=="__main__":main()
