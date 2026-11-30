"""Separate two-worker ordinary stock, retained and paired native services."""
import argparse
from collections import Counter
import json
import subprocess
from pathlib import Path
import shlex

from paired_build import HERE,DEST as ONE,DISPATCH,TIFA,OUT,BINARY,SERVICE,ident,substitute
from paired_check import service,counts
from tifa_run import inputs

TWO=OUT/"paired_threads"


def main():
    TWO.mkdir(parents=True,exist_ok=True)
    stock=json.loads((DISPATCH/"tifa_build.json").read_text())
    retained=json.loads((HERE/"controls.json").read_text())
    paired=json.loads((HERE/"paired_build.json").read_text())
    assert (ident(BINARY),ident(SERVICE))==(stock["driver_hash"],paired["sha256"][str(SERVICE)])
    retcmd=retained["command"]
    retlib=next(Path(x) for x in retcmd if x.endswith("libtifa-fast.a"))
    assert ident(retlib)==retained["archive"] and ident(Path(retcmd[-1]))==retained["driver"]
    adapter=DISPATCH/"tifa_backend.c"
    assert ident(adapter)==stock["paths"][str(adapter)]
    native=TWO/"backend2.c"
    native.write_text(substitute(adapter.read_text(),".threads=1, .hint=TIFA_FACTOR_RANDOM",
                                                     ".threads=2, .hint=TIFA_FACTOR_RANDOM"))
    cmds=[]
    def link(command, name, objects=()):
        cmd=command[:]
        cmd[cmd.index(str(adapter))]=str(native)
        i=next(j for j,x in enumerate(cmd) if x.endswith("libtifa.a") or x.endswith("libtifa-fast.a"))
        cmd[i:i]=map(str,objects)
        cmd[-1]=str(TWO/name)
        subprocess.run(cmd,check=True)
        cmds.append(cmd)
    link(stock["command"],"stock")
    link(retcmd,"retained")
    flagfile=TIFA/"build/lib/CMakeFiles/tifa_objects.dir/flags.make"
    flags={x.split(" = ",1)[0]:shlex.split(x.split(" = ",1)[1]) for x in flagfile.read_text().splitlines() if x.startswith("C_")}
    def compile(src,obj,extra=()):
        cmd=["/usr/bin/clang",*flags["C_INCLUDES"],*flags["C_FLAGS"],*extra,"-I"+str(TWO),"-I"+str(HERE),"-c",str(src),"-o",str(obj)]
        subprocess.run(cmd,check=True)
        cmds.append(cmd)
    sieve_base=ONE/"siqs_sieve.c"
    kernel=ONE/"paired.o"
    assert all(ident(x)==paired["sha256"][str(x)] for x in (sieve_base,kernel,HERE/"paired_hook.h"))
    prod_src=TWO/"siqs_sieve.c"
    src=substitute(sieve_base.read_text(),"!sieve->use_buckets && tifa_threads()==1",
                          "!sieve->use_buckets && tifa_threads()<=2")
    prod_src.write_text(substitute(src,'#include "paired_hook.h"','#include "'+str(HERE/"paired_hook.h")+'"'))
    obj=TWO/"paired.o"
    compile(prod_src,obj)
    link(stock["command"],"paired",(obj,kernel))

    # The diagnostic role and aggregate counters use atomics; no production counter exists.
    header=(HERE/"paired_hook.h").read_text()
    header=substitute(header,"    bool ready;","    bool ready;\n    _Atomic unsigned worker_role;")
    header=substitute(header,"static uint64_t pairs_checked","static _Atomic uint64_t pairs_checked")
    header=substitute(header,"static void check_pair(",'''static _Atomic uint64_t visits[2], worker_pairs[2];
void paired_worker_role(siqs_sieve_t *s, unsigned role) {
    struct paired_context *x=(struct paired_context*)s;
    unsigned prev=atomic_exchange_explicit(&x->worker_role,role+1,memory_order_relaxed);
    if (role>1 || (prev && prev!=role+1)) abort();
    visits[role]++;
}
static void check_pair(''')
    header=substitute(header,"    pairs_checked++;",'''    unsigned role=atomic_load(&((struct paired_context*)s)->worker_role);
    if (role) worker_pairs[role-1]++;
    pairs_checked++;''')
    header=substitute(header,"    fprintf(stderr,\"PAIRS ",'''    fprintf(stderr,"WORKERS %llu %llu %llu %llu SHORT %llu %llu %llu %llu\\n",
        (unsigned long long)visits[0],(unsigned long long)visits[1],
        (unsigned long long)worker_pairs[0],(unsigned long long)worker_pairs[1],
        (unsigned long long)short_pos,(unsigned long long)short_neg,
        (unsigned long long)short_verified,(unsigned long long)short_bytes);
    fprintf(stderr,"PAIRS ''')
    diag_hdr=TWO/"audit_hook.h"
    diag_hdr.write_text('#include "paired_short_check.h"\n'+header)
    audit_src=TWO/"sieve_check.c"
    text=substitute(src,'#include "paired_hook.h"','#include "audit_hook.h"')
    text=substitute(text,"    state->spare=NULL;","    atomic_init(&state->worker_role,0);\n    state->spare=NULL;")
    text=substitute(text,"    ecode = paired_fill(sieve) ? SUCCESS : fill_sieve_chunk(sieve);",
                    "    ecode = paired_fill(sieve) ? SUCCESS : fill_sieve_chunk(sieve);\n    signed_short(sieve);")
    audit_src.write_text(text)
    audit_obj=TWO/"sieve_check.o"
    compile(audit_src,audit_obj,["-DPAIRED_CHECK"])

    siqs=TIFA/"tifa_factor-0.5.2/lib/algo/src/siqs.c"
    receipt=json.loads((HERE/"build.json").read_text())
    assert receipt["sha256"][str(siqs)]==ident(siqs)
    worker=TWO/"siqs_worker_check.c"
    anchor="    const bool caller = !w->own_sieve;"
    worker.write_text(substitute(siqs.read_text(),anchor,anchor+
        "\n    extern void paired_worker_role(siqs_sieve_t*,unsigned);\n    paired_worker_role(ctx->sieve,caller ? 0 : 1);"))
    worker_obj=TWO/"worker_check.o"
    compile(worker,worker_obj)
    link(stock["command"],"verify",(audit_obj,worker_obj,kernel))
    files=[BINARY,SERVICE,kernel,retlib,Path(stock["archive"]),adapter,native,siqs,sieve_base,prod_src,
           audit_src,worker,diag_hdr,flagfile,HERE/"paired_short_check.h",Path(__file__),
           *(TWO/name for name in ("stock","retained","paired","verify"))]
    out=dict(commands=cmds,sha256={str(p):ident(p) for p in files},threads=2)
    (HERE/"paired_threads_build.json").write_text(json.dumps(out,indent=2)+"\n")


def check():
    all_cases={k:v for p in ("k","l") for k,v in inputs(p).items()}
    from ordinary import read_rows
    route=read_rows(HERE/"case_routes.tsv")
    bybits=sorted([r for r in route if r["siqs_calls"]=="1"],key=lambda r:int(r["operand_bits"]))
    # The largest known cofactor exercises stock's multi-chunk tail; central
    # cofactors exercise two active workers and bounded one-chunk buffers.
    sample=[bybits[len(bybits)//2],bybits[-3],bybits[-1],next(r for r in route if r["siqs_calls"]=="0")]
    cases=[all_cases[r["id"]] for r in sample]
    totals=Counter();worker_total=Counter();a4=0
    for name in ("stock","retained","paired","verify"):
        n,stderr=service(TWO/name,cases)
        a4+=n
        if name=="verify":
            totals.update(counts(stderr))
            line=[x for x in stderr.splitlines() if x.startswith("WORKERS ")]
            assert len(line)==1
            values=line[0].split()
            assert values[5]=="SHORT"
            worker_total.update(dict(zip("worker0_visits worker1_visits worker0_pairs worker1_pairs short_pos short_neg checked_short checked_short_bytes".split(),
                                         map(int,values[1:5]+values[6:]),strict=True)))
    assert min(worker_total.values())>0 and totals["used"] and totals["checked_bytes"]
    audit=dict(ids=[c["id"] for c in cases],validated_vectors=len(cases)*4,A4=a4,paired=totals,worker=worker_total)
    (HERE/"paired_threads_check.json").write_text(json.dumps(audit,indent=2)+"\n")
    print(audit)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","check"))
    if parser.parse_args().action=="build":main()
    else:check()
