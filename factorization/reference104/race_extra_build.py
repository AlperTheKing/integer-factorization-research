"""Build the portable reference caller in an isolated copy of the pinned sources."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

from rustlib_build import REVISION, digest

HERE=Path(__file__).resolve().parent

# The PARI matrix indexing and stack restoration use the installed version's
# public C macros. Both prime factors are exported without word truncation.
PARI_BRIDGE = r"""
#include <pari/pari.h>
#include <stdint.h>
#include <string.h>
int extra_pari_init(void) {
    pari_init(16UL << 20, 500000);
    return PARI_VERSION_CODE == PARI_VERSION(2,19,1) && !strcmp(PARI_MT_ENGINE,"single")
        && mt_nbthreads() == 1 && !factor_add_primes && !factor_proven;
}
void extra_pari_close(void) { pari_close(); }
int extra_pari_factor(uint64_t hi, uint64_t lo, char *p, char *q) {
    pari_sp mark = avma;
    GEN mat = factorint(uutoi(hi,lo),0);
    int ok = typ(mat) == t_MAT && lg(mat) == 3 && lg(gel(mat,1)) == 3 && lg(gel(mat,2)) == 3
        && equali1(gcoeff(mat,1,2)) && equali1(gcoeff(mat,2,2));
    if (ok) {
        char *a = GENtostr(gcoeff(mat,1,1));
        char *b = GENtostr(gcoeff(mat,2,1));
        ok = strlen(a)<48 && strlen(b)<48;
        if (ok) { strcpy(p,a); strcpy(q,b); }
        pari_free(a); pari_free(b);
    }
    avma = mark;
    return ok;
}
"""

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ("yama","cache","pari","native","gmp","out"):
        cli.add_argument(k,type=lambda s:Path(s).resolve())
    a=cli.parse_args()
    old=json.loads((a.yama/"build.json").read_text())
    assert old["revision"]==REVISION and sum(old["portable_guards"].values())==211
    a.out.mkdir()
    source=a.out/"portable"
    shutil.copytree(a.yama/"portable",source)
    shutil.copytree(a.yama/"wide-0.7.33",a.out/"wide-0.7.33")
    cache=a.out/"cargo"
    shutil.copytree(a.cache,cache)
    shutil.copyfile(HERE/"race_extra.rs",source/"src/bin/rustlib.rs")
    bridge=a.out/"bridge.c"
    bridge.write_text(PARI_BRIDGE)
    subprocess.run(["clang","-O3","-fno-vectorize","-fno-slp-vectorize","-I"+str(a.pari/"include"),
                    "-I"+str(a.gmp/"include"),"-c",bridge,"-o",a.out/"bridge.o"],check=True)
    flags="-C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp"
    env=dict(os.environ,CARGO_HOME=str(cache),CARGO_TARGET_DIR=str(a.out/"target"),RUSTFLAGS=flags)
    links=["-C","link-arg="+str(a.out/"bridge.o"),
           "-L","native="+str(a.pari/"lib"),"-l","static=pari","-L","native="+str(a.gmp/"lib"),
           "-l","gmp","-L","native="+str(a.native),"-l","racenative",
           "-C","link-arg=-Wl,-rpath,"+str(a.native)]
    with (a.out/"cargo.log").open("w") as log:
        subprocess.run(["cargo","rustc","--release","--locked","--offline","-j1","--bin","rustlib","--",*links],
                       cwd=source,env=env,check=True,stdout=log,stderr=log)
    runner=a.out/"extra"
    shutil.copy2(a.out/"target/release/rustlib",runner)
    build=dict(yama_commit=REVISION,rustflags=flags,pari_engine="2.19.1 single",
               sha256={p.name:digest(p) for p in (runner,HERE/"race_extra.rs",Path(__file__),source/"Cargo.lock",
                       a.pari/"lib/libpari.a",a.native/"libracenative.dylib",a.yama/"build.json")})
    (a.out/"race_extra-build.json").write_text(json.dumps(build,indent=2)+"\n")


if __name__=="__main__":
    main()
