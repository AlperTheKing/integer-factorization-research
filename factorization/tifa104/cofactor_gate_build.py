"""Build an untimed observation service and a 80/120-bit native parameter probe."""
import argparse
from pathlib import Path
from build_variant import compile_objects,link
from tail_build import one

HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('stock','package','driver','gmp','flint','mpfr','out'):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    a.out.mkdir()
    archive=a.package/'libtifa-fast.a'
    solver=(a.package/'siqs.c').read_text()
    sieve=(a.package/'siqs_sieve.c').read_text()
    q='    set_siqs_sieve_threshold(context->sieve, params->threshold);'
    solver=one(solver,q,q+'''
    fprintf(stderr,"CTX %u %u %u %u %u %u %u %u %u %u\\n",params->nprimes_in_base,
        params->sieve_half_width,params->threshold,params->nprimes_tdiv,params->nrelations,
        params->use_large_primes,params->extra_primes_in_a,context->sieve->threshold,
        (unsigned)params->linalg_method, context->sieve->nchunks);''')
    q='            compute_reduced_polynomial_values(context);'
    solver=one(solver,q,'''            extern unsigned long long gate_survivors;
            gate_survivors+=context->xpool->length-ncands;
'''+q)
    q='        keep_relations_with_smooth_gx(context);'
    solver=one(solver,q,'''        extern unsigned long long gate_offered,gate_batches;
        gate_offered+=context->cand_u->length;
        gate_batches++;
'''+q)
    q='    START_EXTRA_TIMER(fill);'
    sieve=one(sieve,q,q+'''
    extern unsigned long long gate_fills,gate_marks;
    gate_fills++; gate_marks+=sieve->sieve->length;
''')
    objs=compile_objects(a.stock,a.out/'obs',{'siqs.c':solver,'siqs_sieve.c':sieve})
    bridge=a.driver.read_text()
    q='int main(void)'
    bridge=one(bridge,q,'unsigned long long gate_fills,gate_marks,gate_survivors,gate_offered,gate_batches;\n'+q)
    q='        uint64_t cpu = nanos(CLOCK_THREAD_CPUTIME_ID);'
    bridge=one(bridge,q,'''        gate_fills=gate_marks=gate_survivors=gate_offered=gate_batches=0;
        fprintf(stderr,"N %s\\n",hex);
'''+q)
    q='        if (p != expected_p || q != expected_q) abort();'
    bridge=one(bridge,q,q+'''
        fprintf(stderr,"END %llu %llu %llu %llu %llu\\n",gate_fills,gate_marks,gate_survivors,gate_offered,gate_batches);''')
    path=a.out/'driver.c';path.write_text(bridge)
    link(a.stock,a.out/'diagnostic',path,objs,a.flint,a.gmp,a.mpfr,archive=archive)
    src=(HERE/'tune_probe.c').read_text()
    src=one(src,'for (unsigned bits = 72; bits <= 104; bits++)','for (unsigned bits=80;bits<=120;bits+=40)')
    src=one(src,'if (found != expect_table) return 3;', '(void)expect_table;')
    path=a.out/'probe.c';path.write_text(src)
    link(a.stock,a.out/'probe',path,[],a.flint,a.gmp,a.mpfr,archive=archive)


if __name__=='__main__':main()
