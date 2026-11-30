"""Instrument final SIQS entry without changing the frozen release executables."""
import json
from pathlib import Path
import subprocess
from fresh_ordinary import HERE,digest

BASE=Path("/private/tmp/factor-power-dispatch/stock_tifa")
NATIVE=BASE/"early_factor"
STRIDE=BASE/"early_stride"
DEST=BASE/"early_routes"

def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

def main():
    DEST.mkdir(exist_ok=True,parents=True)
    paths=[HERE/"route_build.py"]
    commands=[]
    records={a:json.loads((HERE/f"{a}_build.json").read_text()) for a in ("native","stride")}
    for a,d in records.items():
        paths.append(HERE/f"{a}_build.json")
        assert all(digest(Path(p))==h for p,h in d["sha256"].items())
    # A stride service always uses the original early policy. Add the very same
    # stock diagnostic hooks as its native counterpart before the unchanged stride call.
    native_src=NATIVE/"tifa_factor.c"; stride_src=STRIDE/"tifa_factor.c"
    native=native_src.read_text(); stride=stride_src.read_text()
    begin="static ecode_t run_ecm_prepass("
    diagnostics="extern bool early_replace("
    end="static ecode_t run_prestages("
    assert stride.count(begin)==native.count(begin)==1 and native.count(diagnostics)==1
    stride=stride[:stride.index(begin)]+native[native.index(diagnostics):native.index(end)]+stride[stride.index(end):]
    siqs="    siqs_params_t params;"
    note='    gmp_fprintf(stderr,"SIEVE_ENTRY\\t%Zx\\n",n);\n'
    objnative=NATIVE/"checked-tifa_factor.o";objstride=STRIDE/"checked.o"
    links=[]
    for kind,code,old,old_object,dir_ in (("native",native,native_src,objnative,NATIVE),("stride",stride,stride_src,objstride,STRIDE)):
        source=DEST/(kind+".c");source.write_text(once(code,siqs,note+siqs))
        build=records[kind]["commands"]
        cc=next(c.copy() for c in build if c[-1]==str(old_object))
        cc[cc.index(str(old))]=str(source)
        obj=DEST/(kind+".o");cc[-1]=str(obj)
        subprocess.run(cc,check=True);commands.append(cc)
        driver=DEST/kind
        link=next(c.copy() for c in build if c[-1]==str(dir_/"checked"))
        link[link.index(str(old_object))]=str(obj)
        if kind=="stride":
            pos=link.index(str(obj))+1
            link[pos:pos]=[str(NATIVE/"checked-ecm_schedule.o"),str(NATIVE/"mode.o"),str(NATIVE/"libearly_gmpecm.dylib")]
        link[-1]=str(driver)
        subprocess.run(link,check=True);commands.append(link)
        paths+= [source,obj,driver,dir_/"checked"]
    for lib in [NATIVE/"libearly_gmpecm.dylib",STRIDE/"libstride.dylib"]:
        symlink=DEST/lib.name
        if not symlink.exists():symlink.symlink_to(lib)
        assert symlink.resolve()==lib
        links.append(str(symlink))
        paths.append(lib)
    receipt=dict(commands=commands,library_links=links,sha256={str(p):digest(p) for p in paths})
    (HERE/"route_build.json").write_text(json.dumps(receipt,indent=2)+"\n")

if __name__=="__main__":main()
