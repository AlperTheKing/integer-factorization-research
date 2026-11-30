"""Build an isolated SIQS object over the pinned stock TIFA 0.5.2 archive."""
import json
from pathlib import Path
import shlex
import subprocess
import sys

HERE = Path(__file__).resolve().parent
DISPATCH = HERE.parent / "power_dispatch"
sys.path.insert(0,str(DISPATCH))
from tifa_build import TIFA, OUT, BINARY, ident, substitute

DEST=OUT/"internal_siqs"
PROFILE=DEST/"profile"
PHASES="call init clear collect fill scan values smooth matrix linear extract".split()
TAGS="solve serial threaded precheck lp dense sparse bern recurse retry".split()


def insert(src,needle,line):
    return substitute(src,needle,line+"\n"+needle)


def at_scope(src,name,phase):
    key=f"static ecode_t {name}(factoring_machine_t* const machine) {{"
    return substitute(src,key,key+f"\n    QSCOPE({phase});")


def main():
    DEST.mkdir(exist_ok=True,parents=True)
    freeze=json.loads((DISPATCH/"tifa_build.json").read_text())
    lib=Path(freeze["archive"])
    assert all(ident(p)==freeze["paths"][str(p)] for p in (BINARY,lib,OUT/"driver.c"))
    root=TIFA/"tifa_factor-0.5.2/lib"
    upstream=root/"algo/src/siqs.c"
    s=upstream.read_text()
    s=insert(s,'    PRINT_INTRO_MSG("self-initializing quadratic sieve");','''    QSCOPE(Q_CALL);
    if (qoperands >= 32 || mpz_sizeinbase(n,2)>204) abort();
    mpz_get_str(qhex[qoperands++],16,n);''')
    for fn,phase in (("init_siqs_context","Q_INIT"),("clear_siqs_context","Q_CLEAR"),("collect_and_solve","Q_CALL")):
        s=at_scope(s,fn,phase)
    s=insert(s,"        ecode = run_machine(&machine);","        if (attempt) ++qtags[Q_RETRY];")
    s=insert(s,"    ecode_t ecode = (nthreads > 1)",'''    ++qtags[Q_SOLVE];
    ++qtags[nthreads>1 ? Q_THREADED : Q_SERIAL];
    if (context->max_cofactor_bits != 0) ++qtags[Q_PRECHECK];
    if (params->use_large_primes) ++qtags[Q_LP];''')
    for marker,phase in (("PRINT_FACTOR_RES_MSG","Q_MATRIX"),("PRINT_LIN_ALG_MSG","Q_LINEAR"),("PRINT_DED_FACTORS_MSG","Q_EXTRACT")):
        s=insert(s,"    "+marker+";",f"    qenter({phase});")
    s=insert(s,"        bern_71(decomp_list, partial_gx_array, &primes_array);","        ++qtags[Q_BERN];")
    s=insert(s,"        relations = find_dependencies(context->matrix, params->linalg_method);","        ++qtags[Q_DENSE];")
    s=insert(s,"        block_lanczos(sparse, relations);","        ++qtags[Q_SPARSE];")
    s=insert(s,"    return tifa_factor_rec(factors, multis, n, mode);","    ++qtags[Q_RECURSE];\n    QSCOPE(-1);")
    key="static ecode_t collect_relations(siqs_context_t* const context) {"
    a=s.index(key)
    b=s.index("//                     RELATIONS COLLECTED IN SEVERAL THREADS",a)
    serial=s[a:b].replace(key,key+"\n    QSCOPE(Q_COLLECT);")
    for row,phase in (("            fill_sieve(context->sieve);","Q_FILL"),
                      ("            scan_sieve(context->sieve,","Q_SCAN"),
                      ("            compute_reduced_polynomial_values(context);","Q_VALUES"),
                      ("            if (((++fills","Q_COLLECT"),
                      ("        keep_relations_with_smooth_gx(context);","Q_SMOOTH"),
                      ("        idle_batches = (context->smooth_redgx->length","Q_COLLECT")):
        serial=insert(serial,row,row[:len(row)-len(row.lstrip())]+f"qenter({phase});")
    s=s[:a]+serial+s[b:]
    siqs=DEST/"siqs.c"
    siqs.write_text(s)
    header=HERE/"stages.h"
    flags_file=TIFA/"build/lib/CMakeFiles/tifa_objects.dir/flags.make"
    flags={x.split(" = ",1)[0]:shlex.split(x.split(" = ",1)[1]) for x in flags_file.read_text().splitlines() if x.startswith("C_")}
    obj=DEST/"siqs.o"
    compile=["/usr/bin/clang",*flags["C_INCLUDES"],*flags["C_FLAGS"],"-include",str(header),"-c",str(siqs),"-o",str(obj)]
    subprocess.run(compile,check=True)
    source=(OUT/"driver.c").read_text()
    source=substitute(source,"static int use_tifa;", """static int use_tifa;
uint64_t qt[Q_COUNT],qn[Q_COUNT],qtags[Q_TAGCOUNT],qlast;
int qactive=-1;
unsigned qoperands;
char qhex[32][64];
static uint64_t nanoseconds(uint64_t ticks) {
#ifdef __APPLE__
    static mach_timebase_info_data_t scale;
    if (!scale.denom && mach_timebase_info(&scale)) abort();
    return (uint64_t)(((__uint128_t)ticks * scale.numer) / scale.denom);
#else
    return ticks;
#endif
}""")
    source=insert(source,"    uint64_t start = ticks(CLOCK_MONOTONIC);\n    uint64_t cpu",'''    if (qactive!=-1) abort();
    memset(qt,0,sizeof(qt)); memset(qn,0,sizeof(qn)); memset(qtags,0,sizeof(qtags)); qoperands=0;''')
    source=substitute(source,'PRIu64 "\\t%u\\t%u\\t%u\\n", attempt','PRIu64 "\\t%u\\t%u\\t%u", attempt')
    source=insert(source,"    mpz_clear(divisor);",'''    if (qactive!=-1) abort();
    for (int i=0;i<Q_COUNT;i++) printf("\\t%" PRIu64 ",%" PRIu64,qn[i],nanoseconds(qt[i]));
    for (int i=0;i<Q_TAGCOUNT;i++) printf("\\t%" PRIu64,qtags[i]);
    putchar('\\t');
    for (unsigned i=0;i<qoperands;i++) printf("%s%s",i?",":"",qhex[i]);
    putchar('\\n');''')
    driver=DEST/"driver.c"
    driver.write_text(source)
    command=freeze["command"][:]
    command[1:1]=["-include",str(header),"-I"+str(OUT)]
    command[command.index(str(OUT/"driver.c"))]=str(driver)
    command.insert(command.index(str(lib)),str(obj))
    command[-1]=str(PROFILE)
    subprocess.run(command,check=True)
    paths=[BINARY,PROFILE,upstream,lib,siqs,driver,flags_file,header,Path(__file__),DISPATCH/"tifa_build.json"]
    receipt=dict(sha256={str(p):ident(p) for p in paths},commands=[compile,command])
    (HERE/"build.json").write_text(json.dumps(receipt,indent=2)+"\n")


if __name__=="__main__": main()
