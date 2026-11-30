"""Bind portable Rust signed-half fusion to an isolated stock TIFA 0.5.2 sieve object."""
import json
import shlex
import subprocess
from pathlib import Path
from build import HERE,DISPATCH,TIFA,OUT,BINARY,ident,substitute

DEST=OUT/"paired"
SERVICE=DEST/"tifafull"
CHECK=DEST/"verify"
RUST=["rustc","--edition=2021","-O","-C","target-cpu=generic","-C","no-vectorize-loops",
      "-C","no-vectorize-slp","-C","panic=abort"]


def main():
    DEST.mkdir(exist_ok=True,parents=True)
    receipt=json.loads((DISPATCH/"tifa_build.json").read_text())
    assert receipt["driver_hash"]==ident(BINARY)
    lib=Path(receipt["archive"])
    assert receipt["paths"][str(lib)]==ident(lib)
    upstream=TIFA/"tifa_factor-0.5.2/lib/utils/src/siqs_sieve.c"
    text=upstream.read_text()
    text=substitute(text,"#define SIEVE_SLACK 64","#define SIEVE_SLACK 64\n#include \"paired_hook.h\"")
    text=substitute(text,"    siqs_sieve_t* const sieve = tifa_malloc(sizeof(siqs_sieve_t));",
        """    struct paired_context *const state = tifa_malloc(sizeof(*state));
    state->spare=NULL;
    state->ready=false;
    siqs_sieve_t *const sieve=&state->native;""")
    text=substitute(text,"    return sieve;", """    if (sieve->nchunks==1 && !sieve->use_buckets && tifa_threads()==1) {
        state->spare=calloc((size_t)sieve->chunk_size+SIEVE_SLACK,1);
#ifdef PAIRED_CHECK
        if (state->spare) single_eligible++;
#endif
    }
    return sieve;""")
    text=substitute(text,"        free_siqs_poly(sieve->poly);","""        paired_forget(sieve);
        free(((struct paired_context*)sieve)->spare);
        free_siqs_poly(sieve->poly);""")
    text=substitute(text,"    ecode = fill_sieve_chunk(sieve);",
                         "    ecode = paired_fill(sieve) ? SUCCESS : fill_sieve_chunk(sieve);")
    text=substitute(text,"        reset_poly_sols(sieve);",
                         "        if (!((struct paired_context*)sieve)->ready) reset_poly_sols(sieve);")
    text=substitute(text,"    update_polynomial(poly);","    paired_forget(sieve);\n    update_polynomial(poly);")
    text=substitute(text,"    sieve->threshold = threshold;","    paired_forget(sieve);\n    sieve->threshold = threshold;")
    gen=DEST/"siqs_sieve.c"
    gen.write_text(text)
    flagfile=TIFA/"build/lib/CMakeFiles/tifa_objects.dir/flags.make"
    flags={x.split(" = ",1)[0]:shlex.split(x.split(" = ",1)[1]) for x in flagfile.read_text().splitlines() if x.startswith("C_")}
    rust=DEST/"paired.o"
    commands=[[*RUST,"--crate-type=lib","--emit=obj",str(HERE/"paired.rs"),"-o",str(rust)]]
    subprocess.run(commands[0],check=True)
    for exe,defs in ((SERVICE,[]),(CHECK,["-DPAIRED_CHECK"])):
        obj=DEST/(exe.name+".o")
        cc=["/usr/bin/clang",*flags["C_INCLUDES"],*flags["C_FLAGS"],*defs,"-I"+str(HERE),"-c",str(gen),"-o",str(obj)]
        subprocess.run(cc,check=True)
        cmd=receipt["command"][:]
        pos=cmd.index(str(lib))
        cmd[pos:pos]=[str(obj),str(rust)]
        cmd[-1]=str(exe)
        subprocess.run(cmd,check=True)
        commands.extend([cc,cmd])
    paths=[BINARY,lib,upstream,flagfile,gen,rust,HERE/"paired.rs",HERE/"paired_hook.h",Path(__file__),SERVICE,CHECK]
    (HERE/"paired_build.json").write_text(json.dumps(dict(sha256={str(p):ident(p) for p in paths},commands=commands),indent=2)+"\n")


if __name__=="__main__": main()
