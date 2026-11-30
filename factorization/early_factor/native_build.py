"""Compare entire finite early-factor strategies inside the pinned one-worker TIFA driver."""
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent
STAGES=HERE.parent/"siqs_stages"
sys.path.insert(0,str(STAGES))
from build import OUT,TIFA,DISPATCH,ident,substitute

DEST=OUT/"early_factor"
GMP_ROOT=Path("/private/tmp/asal-prepass-gmpecm")
GMP=GMP_ROOT/"ecm-7.0.7"
SOURCE=Path("/private/tmp/asal-prepass-ecm-7.0.7.tar.gz")
GMP_ARCHIVE=GMP/".libs/libecm.a"
SOURCE_URL="https://mirror.metanet.ch/sage/spkg/upstream/ecm/ecm-7.0.7.tar.gz"
SOURCE_SHA="0e8642ab03e8b0fcd9da63249ba0e870c4918fee8df87caf63eff9038176ab6e"
CONFIG=["./configure","--disable-shared","--enable-static","--disable-openmp","--disable-sse2",
        "--disable-asm-redc","--disable-gmp-cflags","--with-gmp=/opt/homebrew/opt/gmp","CC=clang",
        "CFLAGS=-O3 -DNDEBUG -fno-vectorize -fno-slp-vectorize"]

def gmpecm():
    assert ident(SOURCE)==SOURCE_SHA
    if not GMP.exists():
        GMP_ROOT.mkdir(exist_ok=True)
        with tarfile.open(SOURCE,"r:gz") as tar:
            tar.extractall(GMP_ROOT,filter="data")
    if not GMP_ARCHIVE.exists():
        subprocess.run(CONFIG,cwd=GMP,check=True)
        subprocess.run(["make","-j2","libecm.la"],cwd=GMP,check=True)
    conf=(GMP/"config.log").read_text()
    assert "OpenMP disabled" in conf and "CFLAGS='-O3 -DNDEBUG -fno-vectorize -fno-slp-vectorize'" in conf

def main():
    gmpecm()
    DEST.mkdir(parents=True,exist_ok=True)
    build=json.loads((STAGES/"combined_build.json").read_text())
    baseline=OUT/"combined/above/driver"
    archive=baseline.parent/"libtifa-combined.a"
    assert all(ident(p)==build["methods"]["above"]["sha256"][str(p)] for p in (baseline,archive))
    stock=json.loads((DISPATCH/"tifa_build.json").read_text())
    flags=TIFA/"build/lib/CMakeFiles/tifa_objects.dir/flags.make"
    fc=TIFA/"tifa_factor-0.5.2/lib/algo/src/tifa_factor.c"
    sched=TIFA/"tifa_factor-0.5.2/lib/utils/src/ecm_schedule.c"
    driver=OUT/"driver.c"
    for p in (fc,flags,driver):
        assert ident(p)==stock["paths"][str(p)]
    for member in ("tifa_factor.c.o","ecm_schedule.c.o"):
        assert subprocess.check_output(["ar","p",str(archive),member])==subprocess.check_output(["ar","p",stock["archive"],member])
    common=next(x[:] for x in build["commands"] if x[-1]==str(baseline))
    opt={k:shlex.split(v) for k,v in (line.split(" = ",1) for line in flags.read_text().splitlines() if line.startswith("C_"))}
    commands=[]
    def run(cmd):
        cmd=list(map(str,cmd))
        subprocess.run(cmd,check=True)
        commands.append(cmd)
    s=substitute(fc.read_text(),"static ecode_t run_ecm_prepass(",
                 "extern bool early_replace(mpz_srcptr,double);\n"
                 "extern bool early_probe(mpz_ptr,mpz_srcptr,ecm_schedule_t*,double,double,bool);\n"
                 "static ecode_t run_ecm_prepass(")
    s=substitute(s,"    if (isinf(budget)) {","""    const bool replacement = early_replace(n,budget);
    if (replacement) {
        schedule = NULL;
        max_bits = TFACTOR_ECM_FBITS;
    } else if (isinf(budget)) {""")
    s=substitute(s,"if (ecm_schedule_prepass(g, n, schedule, budget, max_bits))",
                 "if (early_probe(g,n,schedule,budget,max_bits,replacement))")
    patched_fc=DEST/"tifa_factor.c"
    patched_fc.write_text(s)
    sc=sched.read_text()
    sc=substitute(sc,"static bool run_levels(mpz_t g",'#include "native_schedule.h"\nstatic bool run_levels(mpz_t g')
    sc=substitute(sc,"            if (mont_ecm_nth_curve(g, n, k++, plan)) {",
                  '            EARLY_TRY();\n            if (mont_ecm_nth_curve(g, n, k++, plan)) {\n                EARLY_STAGE("ecm");')
    start=sc.index("bool ecm_schedule_prepass(mpz_t")
    lhs,rhs=sc[:start],sc[start:]
    rhs=substitute(rhs,"if (mont_pm1(g, n, 2, schedule->pm1_plan) == 1) {",
                   'if (mont_pm1(g, n, 2, schedule->pm1_plan) == 1) {\n        EARLY_STAGE("pm1");')
    patched_sc=DEST/"ecm_schedule.c"
    patched_sc.write_text(lhs+rhs)
    patched_driver=DEST/"service.c"
    d=substitute(driver.read_text(),"static int use_tifa;","static int use_tifa;\nextern void early_setup(void);")
    patched_driver.write_text(substitute(d,"if (use_tifa) uniform_tifa_setup();","if (use_tifa) { early_setup(); uniform_tifa_setup(); }"))
    rs=DEST/"mode.o"
    run(["rustc","--edition=2021","--crate-type=lib","--emit=obj","-O","-C","target-cpu=generic",
         "-C","no-vectorize-loops","-C","no-vectorize-slp","-C","panic=abort",HERE/"native_modes.rs","-o",rs])
    g=DEST/"gmplink.o"
    run(["clang","-O3","-std=c11","-DNDEBUG","-fno-vectorize","-fno-slp-vectorize","-I"+str(GMP),
         "-I/opt/homebrew/opt/gmp/include","-c",HERE/"native_gmp.c","-o",g])
    provider=DEST/"libearly_gmpecm.dylib"
    run(["clang","-dynamiclib",g,GMP_ARCHIVE,"-L/opt/homebrew/opt/gmp/lib","-lgmp","-lm",
         "-Wl,-exported_symbol,_early_gmp_levels","-Wl,-install_name,@loader_path/"+provider.name,"-o",provider])
    sources=[HERE/"native_schedule.h",HERE/"native_gmp.c",HERE/"native_modes.rs",Path(__file__),fc,
             sched,flags,archive,driver,baseline,patched_driver,patched_fc,patched_sc,
             GMP/"config.log",GMP/"ecm.h",GMP_ARCHIVE,SOURCE,rs,g,provider,STAGES/"combined_build.json",DISPATCH/"tifa_build.json"]
    for name in ("driver","checked"):
        objs=[]
        for src in (patched_fc,patched_sc):
            obj=DEST/(name+"-"+src.stem+".o")
            run(["/usr/bin/clang",*opt["C_INCLUDES"],*opt["C_FLAGS"],"-I"+str(HERE),
                 *(["-DEARLY_AUDIT","-include","stdio.h"] if name=="checked" else []),"-c",src,"-o",obj])
            objs.append(obj);sources.append(obj)
        link=common[:]
        link[1:1]=["-I"+str(OUT)]
        link[link.index(str(driver))]=str(patched_driver)
        i=link.index(str(archive))
        link[i:i]=[*objs,rs,provider]
        link[-1]=DEST/name
        run(link);sources.append(DEST/name)
    result=dict(archive_source=SOURCE_URL,archive_sha256=SOURCE_SHA,version="7.0.7",configure=CONFIG,
                make=["make","-j2","libecm.la"],commands=commands,sha256={str(p):ident(p) for p in sources})
    (HERE/"native_build.json").write_text(json.dumps(result,indent=2)+"\n")
    print(DEST/"driver",ident(DEST/"driver"))

if __name__=="__main__":main()
