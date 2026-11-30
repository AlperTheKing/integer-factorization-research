"""Build two symbol-isolated PSIQS libraries and the complete scalar TIFA leaf driver."""
import json
from pathlib import Path
import shlex
import shutil
import subprocess

from build_router import HERE,STAGES,LEAF,OUT,BINARY,ident,substitute
from external_leaf_build import EXTERNAL,PIN

DEST=OUT/"siqs_selection_main"
SERVICE=DEST/"driver"
CHECK=DEST/"checked"
Q9=Path("/private/tmp/qs-family-roots/q9")
QBASE=Path("/private/tmp/qs-mainline-moment/quarter/src")
HIST=HERE.parent/"reference104/family_yield"


def dependencies(cc,units):
    deps=set()
    for unit in units:
        stdout=subprocess.check_output([*cc,"-MM",str(unit)],text=True)
        files=shlex.split(stdout.replace("\\\n"," ").split(":",1)[1])
        deps.update(Path(f).resolve() for f in files)
    return deps


def main():
    DEST.mkdir(parents=True,exist_ok=True)
    original=json.loads((STAGES/"external_leaf_build.json").read_text())
    transfer=json.loads((HIST/"transfer_pins.json").read_text())["sha256"]
    old=json.loads((Q9/"root-build.json").read_text())
    assert ident(Q9/"root_main.c")==old["source_sha256"] and old["q"]==9 and old["cache_columns"]==64
    assert ident(Q9/"retained.dylib")==old["release_sha256"]==transfer["q9_rust/retained.dylib"]
    assert subprocess.check_output(["git","-C",str(EXTERNAL),"rev-parse","HEAD"],text=True).strip()==PIN
    subprocess.run(["git","-C",str(EXTERNAL),"diff","--quiet",PIN],check=True)
    paths={HERE/"mainline.rs",HERE/"mainline.h",Path(__file__),STAGES/"external_leaf.h",STAGES/"external_leaf_build.json",
           LEAF/"external_leaf.o",LEAF/"tifa_factor.c",BINARY,OUT/"driver.c",Q9/"root-build.json",Q9/"retained.dylib",
           HIST/"transfer_pins.json",HIST/"root_table.rs",HIST/"transfer_inputs.tsv"}
    for src in (LEAF/"external_leaf.o",LEAF/"tifa_factor.c",BINARY,OUT/"driver.c",STAGES/"external_leaf.h"):
        assert ident(src)==original["sha256"][str(src)]
    commands=[]
    def run(cmd):
        subprocess.run(cmd,check=True)
        commands.append(cmd)
    for name,h in old["dependencies"].items():
        assert ident(Q9/name)==h==transfer["q9_rust/"+name]
        shutil.copy2(Q9/name,DEST/name)
        assert ident(DEST/name)==h
        paths.update([Q9/name,DEST/name])
    assert ident(HIST/"transfer_inputs.tsv")==transfer["transfer_inputs.tsv"]
    names=["siqs.c","lanczos.c","tinyecm64.c","pr32_iter.c"]
    providers=[]
    actual_deps={}
    gmp=Path("/opt/homebrew/Cellar/gmp/6.3.0")
    common=["clang","-O3","-DNDEBUG","-std=c11","-fno-vectorize","-fno-slp-vectorize","-I"+str(gmp/"include"),
            "-falign-loops=32","-DMAINLINE","-DPSIQS","-pthread"]
    for label,base in [("upstream",EXTERNAL),("q9",QBASE)]:
        units=[base/n for n in names]
        flags=[*common,"-I"+str(base),"-Dgmp_siqs="+label+"_siqs","-Dgmp_siqs_free="+label+"_siqs_free"]
        more=[]
        if label=="q9":
            units[0]=Q9/"root_main.c"
            flags[1:1]=["-DFY_CACHE_COLUMNS=64","-I/private/tmp/qs-early-square/bids","-DNATIVE_MODEL=3"]
            more=[str(DEST/n) for n in old["dependencies"]]
            # These flags and the actual source tree must match the old compiled release.
            assert all(x in old["command"] for x in common[1:]) and all(str(u) in old["command"] for u in units)
        actual_deps[label]=dependencies(flags,units)
        paths.update(actual_deps[label])
        provider=DEST/("lib"+label+"_siqs.dylib")
        exported=[label+"_siqs",label+"_siqs_free"]
        cmd=[*flags,"-dynamiclib","-Wl,-install_name,@loader_path/"+provider.name,
             *["-Wl,-exported_symbol,_"+sym for sym in exported],*[str(x) for x in units],
             "-L"+str(gmp/"lib"),*more,"-lgmp","-lm","-lpthread","-o",str(provider)]
        run(cmd)
        symbols=subprocess.check_output(["nm","-gUj",str(provider)],text=True).splitlines()
        assert sorted(symbols)==sorted("_"+sym for sym in exported),symbols
        assert any(f.name=="psiqs_inc.c" for f in actual_deps[label])
        assert any(f.name=="planczos_inc.c" for f in actual_deps[label])
        providers.append(provider)
        paths.add(provider)
    glue=(STAGES/"external_leaf.h").read_text()
    start=glue.index("extern mpz_t *gmp_siqs")
    end=glue.index("extern bool external_leaf_accumulate",start)
    glue=glue[:start]+'#include "mainline.h"\n'+glue[end:]
    glue=substitute(glue,"    mpz_t *parts=gmp_siqs(n,&count,1000,0);","""    const size_t bits=mpz_sizeinbase(n,2);
    const bool q9=mainline_q9_width(bits,q9_enabled);
    main_factor_fn factor=q9 ? q9_siqs : upstream_siqs;
    main_free_fn release=q9 ? q9_siqs_free : upstream_siqs_free;
#ifdef EXTERNAL_LEAF_CHECK
    gmp_fprintf(stderr,"MAINLEAF\\t%zu\\t%c\\t%u\\t%Zx\\n",bits,q9 ? 'Q' : 'M',main_workers,n);
#endif
    mpz_t *parts=factor(n,&count,1000,0,main_workers,0);""")
    assert glue.count("gmp_siqs_free(parts,count)")==2
    glue=glue.replace("gmp_siqs_free(parts,count)","release(parts,count)")
    provider_header=DEST/"provider_leaf.h";provider_header.write_text(glue)
    src=DEST/"tifa_factor.c"
    src.write_text(substitute((LEAF/"tifa_factor.c").read_text(),'#include "external_leaf.h"','#include "provider_leaf.h"'))
    obj=DEST/"mainline.o"
    run(["rustc","--edition=2021","--crate-type=lib","--emit=obj","-O","-C","target-cpu=generic","-C","panic=abort",
         "-C","no-vectorize-loops","-C","no-vectorize-slp",str(HERE/"mainline.rs"),"-o",str(obj)])
    paths.update([provider_header,src,obj])
    for prev,out in [(LEAF/"driver",SERVICE),(LEAF/"checked",CHECK)]:
        link=next(c[:] for c in original["commands"] if c[-1]==str(prev))
        prev_obj=LEAF/(prev.name+".o")
        cc=next(c[:] for c in original["commands"] if c[-1]==str(prev_obj))
        cc[1:1]=["-I"+str(HERE),"-I"+str(DEST),"-include","stdio.h"]
        cc[cc.index(str(LEAF/"tifa_factor.c"))]=str(src)
        new_obj=DEST/prev_obj.name; cc[-1]=str(new_obj)
        run(cc)
        base_driver=OUT/"driver.c" if prev.name=="driver" else LEAF/"checked_driver.c"
        assert ident(base_driver)==original["sha256"][str(base_driver)]
        d=substitute(base_driver.read_text(),"static int use_tifa;","static int use_tifa;\nvoid mainline_setup(void);")
        d=substitute(d,"    if (use_tifa) uniform_tifa_setup();","    if (use_tifa) { mainline_setup(); uniform_tifa_setup(); }")
        drv=DEST/(out.name+".c");drv.write_text(d)
        link[1:1]=["-I"+str(OUT)]
        link[link.index(str(base_driver))]=str(drv)
        pos=link.index(str(LEAF/"libexternal_gmp_siqs.dylib"))
        link[pos:pos+1]=[str(obj),*[str(x) for x in providers]]
        link[link.index(str(prev_obj))]=str(new_obj)
        link[-1]=str(out)
        run(link)
        paths.update([base_driver,drv,new_obj,out])
        paths.update(Path(x) for x in link if x.endswith(".a"))
    receipt=dict(upstream_commit=PIN,worker_setting="API worker request; upstream coordinator may run in addition",
                 source_dependencies={name:sorted(str(p) for p in deps) for name,deps in actual_deps.items()},
                 dependencies_tool="clang -MM per source using actual definitions and include paths",
                 events=original["events"],commands=commands,sha256={str(p):ident(p) for p in sorted(paths)})
    (HERE/"mainline_build.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(SERVICE,ident(SERVICE))


if __name__=="__main__": main()
