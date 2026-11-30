"""Overlay a scalar leaf chooser on the pinned combined TIFA and embedded msiqs builds."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
STAGES=HERE.parent/"siqs_stages"
sys.path.insert(0,str(STAGES))
from external_leaf_build import DEST as LEAF, EVENTS
from build import OUT,TIFA,DISPATCH,BINARY,ident,substitute

DEST=OUT/"siqs_selection"
SERVICE=DEST/"driver"
CHECK=DEST/"checked"
ENV="SIQS_LEAF_THRESHOLD"


def main():
    DEST.mkdir(parents=True,exist_ok=True)
    c=json.loads((STAGES/"combined_build.json").read_text())["methods"]["above"]["sha256"]
    e=json.loads((STAGES/"external_leaf_build.json").read_text())
    frozen=json.loads((DISPATCH/"tifa_build.json").read_text())
    checks=(STAGES/"external_leaf.h",LEAF/"external_leaf.o",LEAF/"libexternal_gmp_siqs.dylib",
            LEAF/"tifa_factor.c",OUT/"driver.c",BINARY)
    for p in checks: assert ident(p)==e["sha256"][str(p)]
    archive=OUT/"combined/above/libtifa-combined.a"
    assert ident(archive)==c[str(archive)]
    old=Path(frozen["archive"])
    assert subprocess.check_output(["ar","p",str(archive),"tifa_factor.c.o"])==subprocess.check_output(["ar","p",str(old),"tifa_factor.c.o"])
    so=DEST/"libexternal_gmp_siqs.dylib"
    shutil.copy2(LEAF/so.name,so)
    assert ident(so)==e["sha256"][str(LEAF/so.name)]
    s=(LEAF/"tifa_factor.c").read_text()
    s=substitute(s,'#include "external_leaf.h"','#include "external_leaf.h"\n#include "router.h"')
    s=substitute(s,'''    if (external_leaf(factors,multis,n,mode))
        return mode_to_outcome[mode];
    LE_COUNT(LE_STOCK);''','''    if (router_select(sizen,threshold_value)) {
        router_record(n,'E');
        if (external_leaf(factors,multis,n,mode)) return mode_to_outcome[mode];
        router_record(n,'F');
        LE_COUNT(LE_STOCK);
    } else {
        router_record(n,'C');
    }''')
    src=DEST/"tifa_factor.c"
    src.write_text(s)
    rs=DEST/"router.o"
    cmds=[]
    def run(cmd):
        subprocess.run(cmd,check=True)
        cmds.append(cmd)
    run(["rustc","--edition=2021","--crate-type=lib","--emit=obj","-O","-C","target-cpu=generic",
         "-C","no-vectorize-loops","-C","no-vectorize-slp","-C","panic=abort",str(HERE/"router.rs"),"-o",str(rs)])
    paths=[*checks,archive,old,src,rs,so,HERE/"router.rs",HERE/"router.h",Path(__file__),
           STAGES/"combined_build.json",STAGES/"external_leaf_build.json",DISPATCH/"tifa_build.json"]
    for debug,exe in ((False,SERVICE),(True,CHECK)):
        selected=LEAF/("checked" if debug else "driver")
        link=next(x[:] for x in e["commands"] if x[-1]==str(selected))
        oldobj=LEAF/(selected.name+".o")
        cc=next(x[:] for x in e["commands"] if x[-1]==str(oldobj))
        cc[1:1]=["-I"+str(HERE)]+(["-DROUTER_CHECK","-include","stdio.h"] if debug else [])
        cc[cc.index(str(LEAF/"tifa_factor.c"))]=str(src)
        obj=DEST/(exe.name+".o")
        cc[-1]=str(obj)
        run(cc)
        driver=LEAF/"checked_driver.c" if debug else OUT/"driver.c"
        if debug: assert ident(driver)==e["sha256"][str(driver)]
        d=substitute(driver.read_text(),"static int use_tifa;","static int use_tifa;\nvoid router_setup(void);")
        d=substitute(d,"    if (use_tifa) uniform_tifa_setup();","    if (use_tifa) { router_setup(); uniform_tifa_setup(); }")
        if debug:
            d=substitute(d,"static int use_tifa;","static int use_tifa;\n_Thread_local unsigned long router_request;")
            d=substitute(d,"    unsigned jobs = 0;","    ++router_request;\n    unsigned jobs = 0;")
        new_driver=DEST/(exe.name+".c")
        new_driver.write_text(d)
        link[1:1]=["-I"+str(OUT)]
        link[link.index(str(driver))]=str(new_driver)
        link[link.index(str(old))]=str(archive)
        link[link.index(str(LEAF/so.name))]=str(so)
        idx=link.index(str(oldobj))
        link[idx:idx+1]=[str(obj),str(rs)]
        link[-1]=str(exe)
        run(link)
        paths.extend([exe,obj,new_driver])
    receipt=dict(environment=ENV,default_threshold=513,events=EVENTS,commands=cmds,
                 sha256={str(p):ident(p) for p in paths})
    (HERE/"build_router.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(SERVICE,ident(SERVICE))


if __name__=="__main__": main()
