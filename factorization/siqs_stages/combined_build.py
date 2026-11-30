"""Produce two complete scalar TIFA archives by extending the retained release."""
from collections import Counter
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile

from paired_build import HERE,DEST as ONE,OUT,TIFA,ident,substitute
from controls import LIB,PACKAGE

DEST=OUT/"combined"
EXES={name:DEST/name/"driver" for name in ("all","above")}
BASE_DIGEST="3b45eff45681546d5584cb51f4e3faff09db6411adb82ff72ac42b68f0685330"


def source(original,rule):
    s=substitute(original,"#define SIEVE_SLACK 64",'#define SIEVE_SLACK 64\n#include "paired_hook.h"')
    s=substitute(s,"(uint32_t *)(s + 1)","(uint32_t *)((struct paired_context *)s + 1)")
    s=substitute(s,"    siqs_sieve_t* const sieve = tifa_malloc(sizeof(siqs_sieve_t) +",
                        "    struct paired_context *const state=tifa_malloc(sizeof(*state) +")
    s=substitute(s,"    INIT_EXTRA_TIMER(init_poly);","""    _Static_assert(sizeof(struct paired_context)%_Alignof(uint32_t)==0,"trailing uint32_t alignment");
    siqs_sieve_t *const sieve=&state->native;
    state->spare=NULL;
    state->ready=false;
    INIT_EXTRA_TIMER(init_poly);""")
    gate="sieve->nchunks==1 && !sieve->use_buckets && tifa_threads()==1"
    if rule=="above":gate+=" && !single_rust_fill(sieve)"
    s=substitute(s,"    return sieve;",f"""    if ({gate}) {{
        state->spare=calloc((size_t)sieve->chunk_size+SIEVE_SLACK,1);
#ifdef PAIRED_CHECK
        if (state->spare) single_eligible++;
#endif
    }}
    return sieve;""")
    s=substitute(s,"        free_siqs_poly(sieve->poly);","""        paired_forget(sieve);
        free(((struct paired_context*)sieve)->spare);
        free_siqs_poly(sieve->poly);""")
    s=substitute(s,"    ecode = fill_sieve_chunk(sieve);", """    ecode = paired_fill(sieve) ? SUCCESS : fill_sieve_chunk(sieve);""")
    s=substitute(s,"        if (!single_rust_fill(sieve)) reset_poly_sols(sieve);",
        "        if (!single_rust_fill(sieve) && !((struct paired_context*)sieve)->ready) reset_poly_sols(sieve);")
    s=substitute(s,"    update_polynomial(poly);","    paired_forget(sieve);\n    update_polynomial(poly);")
    s=substitute(s,"    sieve->threshold = threshold;","    paired_forget(sieve);\n    sieve->threshold = threshold;")
    # Additional branch census for the oracle only.
    s=substitute(s,"#define RUST_SINGLE_MAX_BASE 1024U","""#define RUST_SINGLE_MAX_BASE 1024U
#ifdef PAIRED_CHECK
static uint64_t small_retained_calls;
__attribute__((destructor)) static void retained_count(void) {
    fprintf(stderr,"RETAINED %llu\\n",(unsigned long long)small_retained_calls);
}
#endif""")
    s=substitute(s,"    if (single_rust_fill(sieve)) {\n        if (sieve->next_chunkno_to_fill > 0)",
        """    if (single_rust_fill(sieve)) {
#ifdef PAIRED_CHECK
        small_retained_calls++;
#endif
        if (sieve->next_chunkno_to_fill > 0)""")
    return s


def members(path):
    return Counter(x for x in subprocess.check_output(["ar","t",path],text=True).splitlines() if x.endswith(".o"))


def main():
    original=LIB.parent/"siqs_sieve.c"
    pinned=json.loads((HERE/"controls.json").read_text())
    assert ident(LIB)==pinned["archive"]==PACKAGE and ident(original)==BASE_DIGEST
    assert subprocess.check_output(["ar","p",LIB,"siqs_sieve.c.o"])==(LIB.parent/"siqs_sieve.c.o").read_bytes()
    assert "#define RUST_SINGLE_MAX_BASE 1024U" in original.read_text()
    prev=json.loads((HERE/"paired_build.json").read_text())["sha256"]
    parent_kernel=ONE/"paired.o"
    assert all(ident(x)==prev[str(x)] for x in (parent_kernel,HERE/"paired_hook.h"))
    flagfile=TIFA/"build/lib/CMakeFiles/tifa_objects.dir/flags.make"
    flags={x.split(" = ",1)[0]:shlex.split(x.split(" = ",1)[1]) for x in flagfile.read_text().splitlines() if x.startswith("C_")}
    keep=members(LIB)
    metadata={};commands=[]
    env=dict(os.environ,ZERO_AR_DATE="1")
    def do(cmd):
        subprocess.run(cmd,check=True,env=env)
        commands.append(list(map(str,cmd)))
    for name,exe in EXES.items():
        root=exe.parent
        root.mkdir(exist_ok=True,parents=True)
        gen=root/"siqs_sieve.c"
        gen.write_text(source(original.read_text(),name))
        archive=root/"libtifa-combined.a"
        prod=root/"siqs_sieve.c.o"
        checked=root/"checks.o"
        def compile(variant,defs):
            do(["/usr/bin/clang",*flags["C_INCLUDES"],*flags["C_FLAGS"],*defs,"-I"+str(HERE),"-c",gen,"-o",variant])
        compile(prod,[])
        compile(checked,["-DPAIRED_CHECK"])
        shutil.copyfile(LIB,archive)
        do(["ar","r",archive,prod,parent_kernel]);do(["ranlib",archive])
        assert members(archive)==keep+Counter({"paired.o":1})
        with tempfile.TemporaryDirectory() as tmp:
            for label,lib in [("old",LIB),("new",archive)]:
                p=Path(tmp)/label;p.mkdir()
                subprocess.run(["ar","x",lib],cwd=p,check=True)
            for member in keep:
                f=Path(tmp)/"new"/member
                eq=prod if member==prod.name else Path(tmp)/"old"/member
                assert f.read_bytes()==eq.read_bytes(),member
            assert (Path(tmp)/"new"/"paired.o").read_bytes()==parent_kernel.read_bytes()
        for output,extra in [(exe,[]),(root/"verify",[checked])]:
            cmd=pinned["command"][:]
            i=cmd.index(str(LIB))
            cmd[i:i+1]=[*extra,archive]
            cmd[-1]=output
            do(cmd)
        paths=[gen,prod,archive,exe,root/"verify"]
        metadata[name]=dict(sha256={str(f):ident(f) for f in paths},retained_objects_unchanged=len(keep)-1,
                paired_cutoff="all eligible" if name=="all" else "only when !single_rust_fill(sieve)")
    files=[HERE/"combined_build.py",HERE/"paired_hook.h",original,LIB,parent_kernel,flagfile]
    result=dict(methods=metadata,commands=commands,source_sha256={str(f):ident(f) for f in files})
    (HERE/"combined_build.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__": main()
