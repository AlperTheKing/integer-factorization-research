"""Insert a single progress observation into the retained scalar TIFA package."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from hybrid_shape_build import digest, ROOT_PRODUCT, replace
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tifa104'))
from build_variant import compile_objects, source_root
from smooth_power_build import weighted_object

HEAD = '#include "qs_checkpoint.h"\n'
BLOCK = '''
/* Reuse the live release schedule and try the first whole level following
   the stock general prepass for these three input widths. */
static ecm_schedule_t *qc_schedule;
int qc_extra(mpz_ptr factor, mpz_srcptr n) {
    unsigned bits = mpz_sizeinbase(n, 2);
    unsigned level, first;
    if (bits == 96) { level = 2; first = 4; }
    else if (bits == 112) { level = 3; first = 7; }
    else if (bits == 128) { level = 4; first = 11; }
    else abort();
    if (!qc_schedule || level >= qc_schedule->nlevels) abort();
    const mont_ecm_plan_t *plan = acquire_plan(qc_schedule, level);
    if (!plan) abort();
    int hit = 0;
    qc.b1 = levels[level].b1;
    for (unsigned j = 0; j < levels[level].ncurves; j++) {
        qc.curves++;
        if (mont_ecm_nth_curve(factor, n, first + j, plan)) { hit = 1; break; }
    }
    release_plan(qc_schedule, level);
    return hit;
}
'''
GATE = '''
        if (!qc.seen) {
            qc.seen = 1;
            qc.gained = gained;
            qc.target = context->smooth_redgx->alloced;
            qc.candidates = context->to_collect;
            qc.stored = context->params->use_large_primes ? context->lpt->nrelations : 0;
            qc.before_block = qc_clock();
            qc.tried = checkpoint_choose(qc.mode, gained, qc.positions, qc.threshold,
                                         mpz_getlimbn(context->n,0));
            if (qc.tried) {
                qc.hit = qc_extra(qc_factor, context->n);
                qc.block_ns = qc_clock() - qc.before_block;
                if (qc.hit) return SOME_FACTORS_FOUND;
            }
        }
'''
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('release','package','wide','out'):
        cli.add_argument(key,type=lambda x:Path(x).resolve())
    a=cli.parse_args()
    a.out.mkdir()
    archive=a.package/'libtifa-root-product.a'
    assert digest(archive)==ROOT_PRODUCT
    assert subprocess.check_output(['ar','p',archive,'siqs.c.o']) == (a.package/'siqs.c.o').read_bytes()
    lib=source_root(a.release)/'lib'
    siqs=(a.package/'siqs.c').read_text()
    anchor='            fill_sieve(context->sieve);\n            scan_sieve(context->sieve,'
    siqs=replace(siqs,anchor,anchor.replace('            scan_sieve','            const uint32_t qc_from = context->sieve->scan_begin;\n            scan_sieve'))
    siqs=replace(siqs,'                       context->to_collect);\n\n            compute_reduced_polynomial_values(context);',
                 '                       context->to_collect);\n            if (!qc.seen) qc.positions += context->sieve->scan_begin - qc_from;\n\n            compute_reduced_polynomial_values(context);')
    marker='        const uint32_t gained = context->smooth_redgx->length - nrels;'
    siqs=replace(siqs,marker,marker+GATE)
    anchor='                  : collect_relations(context);'
    siqs=replace(siqs,anchor,anchor+'''
    if (ecode == SOME_FACTORS_FOUND && qc.hit) {
        if (mpz_cmp_ui(qc_factor,1)<=0 || mpz_cmp(qc_factor,context->n)>=0
            || !mpz_divisible_p(context->n,qc_factor)) abort();
        append_mpz_to_array(machine->factors,qc_factor);
        mpz_divexact(qc_factor,context->n,qc_factor);
        append_mpz_to_array(machine->factors,qc_factor);
    }''')
    sched=(lib/'utils/src/ecm_schedule.c').read_text()
    marker='bool ecm_schedule_prepass(mpz_t g, const mpz_t n,'
    sched=replace(sched,marker,BLOCK+marker)
    marker='const double budget, const double max_bits) {'
    sched=replace(sched,marker,marker+'\n    qc_schedule = schedule;')
    bern=(lib/'utils/src/bernsteinisms.c').read_text()
    def paired(s):
        idx=s.index('uint32_t bern_21_rt_pairs_lp_siqs(')
        s0,tail=s[:idx],s[idx:]
        key='                    a_for_smooth_gx->length++;'
        return s0+replace(tail,key,key+'\n                    if (!qc.seen) qc.pairs++;')
    objects=compile_objects(a.release,a.out/'base',{'siqs.c':HEAD+siqs,'ecm_schedule.c':HEAD+sched,
                                'bernsteinisms.c':HEAD+paired(bern)},['-I',str(HERE)])
    power,=compile_objects(a.release,a.out/'power',{'bernsteinisms.c':HEAD+paired(weighted_object(bern,False))},['-I',str(HERE)])
    cmds=json.loads((a.wide/'build.json').read_text())['commands']
    args=list(next(cmd for cmd in cmds if cmd[-1].endswith('/runner')))
    loc=next(i for i,p in enumerate(args) if p.endswith('hybrid_range_service.c'))
    native=list(next(cmd for cmd in cmds if cmd[-1].endswith('/combined.dylib')))
    includes=[p for p in native if p.startswith('-I')]
    router=a.out/'router.o'
    subprocess.run(['rustc','--edition=2021','--crate-type=lib','--emit=obj','-C','opt-level=3',
                    '-C','target-cpu=generic','-C','no-vectorize-loops','-C','no-vectorize-slp',
                    '-C','panic=abort',HERE/'qs_checkpoint.rs','-o',router],check=True)
    args[loc:loc+2]=[str(HERE/'qs_checkpoint.c'),*includes,*map(str,[*objects,power,router,archive])]
    args[-1]=str(a.out/'runner')
    subprocess.run(args,check=True)
    pins={p.name:digest(p) for p in [Path(__file__),HERE/'qs_checkpoint.h',HERE/'qs_checkpoint.c',HERE/'qs_checkpoint.rs',archive,a.out/'runner']}
    (a.out/'build.json').write_text(json.dumps(pins,indent=2)+'\n')
if __name__=='__main__':main()
