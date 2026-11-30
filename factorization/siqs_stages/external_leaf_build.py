"""Attach the pinned serial embedded msiqs provider to TIFA's last-resort SIQS call."""
import json
from pathlib import Path
import shlex
import subprocess

from build import HERE, DISPATCH, OUT, TIFA, BINARY, ident, substitute

DEST=OUT/"external_leaf"
EXTERNAL=Path("/private/tmp/asal-reference104-msiqs")
PIN="9aae19efead320e4848464997c29c5fea3baaef4"
EVENTS="attempt split parts divisor_gcd overlap composite no_split bad recurse_failed stock_fallback trial_gcd".split()


def main():
    DEST.mkdir(exist_ok=True,parents=True)
    receipt=json.loads((DISPATCH/"tifa_build.json").read_text())
    archive=Path(receipt["archive"])
    upstream=TIFA/"tifa_factor-0.5.2/lib/algo/src/tifa_factor.c"
    flagsfile=TIFA/"build/lib/CMakeFiles/tifa_objects.dir/flags.make"
    for p in [archive,BINARY,OUT/"driver.c",flagsfile,upstream]:
        assert receipt["paths"][str(p)]==ident(p)
    assert subprocess.check_output(["git","-C",str(EXTERNAL),"rev-parse","HEAD"],text=True).strip()==PIN
    subprocess.run(["git","-C",str(EXTERNAL),"diff","--quiet",PIN,"--","embedded"],check=True)
    flags={x.split(" = ",1)[0]:shlex.split(x.split(" = ",1)[1]) for x in flagsfile.read_text().splitlines() if x.startswith("C_")}
    e=EXTERNAL/"embedded"
    extpaths=[e/n for n in subprocess.check_output(["git","-C",str(e),"ls-files"],text=True).splitlines()]
    so=DEST/"libexternal_gmp_siqs.dylib"
    rs=DEST/"external_leaf.o"
    commands=[]
    def run(cmd):
        subprocess.run(cmd,check=True)
        commands.append(cmd)
    units=["siqs.c","lanczos.c","pr32_iter.c","tinyecm64.c"]
    run(["clang","-O3","-DNDEBUG","-std=c11","-falign-loops=32","-fno-vectorize","-fno-slp-vectorize",
         "-I/opt/homebrew/opt/gmp/include","-I"+str(e),"-dynamiclib","-Wl,-exported_symbol,_gmp_siqs",
         "-Wl,-exported_symbol,_gmp_siqs_free","-Wl,-install_name,@loader_path/"+so.name,
         *[str(e/n) for n in units],"-L/opt/homebrew/opt/gmp/lib","-lgmp","-lm","-o",str(so)])
    run(["rustc","--edition=2021","--crate-type=lib","--emit=obj","-O","-C","target-cpu=generic","-C","no-vectorize-loops",
         "-C","no-vectorize-slp","-C","panic=abort",str(HERE/"external_leaf.rs"),"-o",str(rs)])
    s=upstream.read_text()
    s=substitute(s,"static ecode_t factor_without_small_primes(mpz_array_t* const factors,\n                                           uint32_array_t* const multis,",
                 '#include "external_leaf.h"\nstatic ecode_t factor_without_small_primes(mpz_array_t* const factors,\n                                           uint32_array_t* const multis,')
    s=substitute(s,"    siqs_params_t params;", """    if (external_leaf(factors,multis,n,mode))
        return mode_to_outcome[mode];
    LE_COUNT(LE_STOCK);
    siqs_params_t params;""")
    native=DEST/"tifa_factor.c"
    native.write_text(s)
    paths=[upstream,archive,BINARY,OUT/"driver.c",flagsfile,HERE/"external_leaf.rs",HERE/"external_leaf.h",
           Path(__file__),DISPATCH/"tifa_build.json",native,rs,so,*extpaths]
    for checked in (False,True):
        name="checked" if checked else "driver"
        obj=DEST/(name+".o")
        defines=["-DEXTERNAL_LEAF_CHECK"] if checked else []
        run(["/usr/bin/clang",*flags["C_INCLUDES"],*flags["C_FLAGS"],*defines,"-I"+str(HERE),"-c",str(native),"-o",str(obj)])
        cmd=receipt["command"][:]
        if checked:
            d=(OUT/"driver.c").read_text()
            d=substitute(d,"static int use_tifa;",f"static int use_tifa;\nextern _Thread_local uint64_t leaf_events[{len(EVENTS)}];")
            d=substitute(d,"    unsigned jobs = 0;","    memset(leaf_events,0,sizeof(leaf_events));\n    unsigned jobs = 0;")
            d=substitute(d,'PRIu64 "\\t%u\\t%u\\t%u\\n", attempt','PRIu64 "\\t%u\\t%u\\t%u", attempt')
            d=substitute(d,"    mpz_clear(divisor);",f'''    for (int i=0;i<{len(EVENTS)};i++) printf("\\t%" PRIu64,leaf_events[i]);
    putchar('\\n');
    mpz_clear(divisor);''')
            driver=DEST/"checked_driver.c"
            driver.write_text(d)
            cmd[1:1]=["-I"+str(OUT)]
            cmd[cmd.index(str(OUT/"driver.c"))]=str(driver)
            paths.append(driver)
        pos=cmd.index(str(archive))
        cmd[pos:pos]=[str(obj),str(rs),str(so)]
        cmd[-1]=str(DEST/name)
        run(cmd)
        paths.extend([obj,DEST/name])
    result=dict(provider_commit=PIN,events=EVENTS,commands=commands,sha256={str(p):ident(p) for p in paths})
    (HERE/"external_leaf_build.json").write_text(json.dumps(result,indent=2)+"\n")
    print(DEST/"driver",ident(DEST/"driver"))


if __name__=="__main__": main()
