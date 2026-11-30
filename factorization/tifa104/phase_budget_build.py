"""Instrument only a copy of the expanded package's SIQS translation unit."""
import argparse
from pathlib import Path
import subprocess
from bench import sha
from build_variant import compile_objects
from tail_build import one

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('stock','package','driver','gmp','flint','mpfr','out'):
        p.add_argument(key,type=Path)
    a = p.parse_args()
    a.out.mkdir()
    if (sha(a.package/'siqs.c') != 'b2271596756ae45ce56f2129d497eaaa89bc27cd60b7eb8691c5bcc1fe7d776e'
        or sha(a.driver) != 'e1d4f0687bd4f3b7681713944d8418ae2527bef55c4dfa2a0ae0a2392ee877ff'):
        raise ValueError('expected the expanded package and its balanced comparison driver')
    src = (a.package/'siqs.c').read_text()
    header = '#include "phase_budget.h"\n'
    src = one(src,'    PRINT_INTRO_MSG("self-initializing quadratic sieve");',
              '    PB_SCOPE(PB_SIQS_OTHER);\n    PRINT_INTRO_MSG("self-initializing quadratic sieve");')
    for name,phase in [('init_siqs_context','INIT'),('clear_siqs_context','CLEAR'),
                       ('collect_and_solve','SIQS_OTHER')]:
        sig = f'static ecode_t {name}(factoring_machine_t* const machine) {{'
        src = one(src,sig,sig+f'\n    PB_SCOPE(PB_{phase});')
    for marker,phase in [('PRINT_FACTOR_RES_MSG','MATRIX'), ('PRINT_LIN_ALG_MSG','LINEAR'),
                         ('PRINT_DED_FACTORS_MSG','EXTRACT')]:
        anchor = '    '+marker+';'
        src = one(src,anchor,'    pb_set(PB_'+phase+');\n'+anchor)
    start = src.index('static ecode_t collect_relations(siqs_context_t* const context) {')
    end = src.index('//                     RELATIONS COLLECTED IN SEVERAL THREADS',start)
    serial = src[start:end]
    sig = 'static ecode_t collect_relations(siqs_context_t* const context) {'
    serial = one(serial,sig,sig+'\n    PB_SCOPE(PB_COLLECT_OTHER);')
    for first,phase in [
        ('            fill_sieve(context->sieve);','FILL'),
        ('            scan_sieve(context->sieve,','SCAN'),
        ('            compute_reduced_polynomial_values(context);','VALUES_FILTER'),
        ('            if (((++fills','COLLECT_OTHER'),
        ('        keep_relations_with_smooth_gx(context);','SMOOTH'),
        ('        const uint32_t gained','COLLECT_OTHER')]:
        indent = first[:len(first)-len(first.lstrip())]
        serial = one(serial,first,indent+'pb_set(PB_'+phase+');\n'+first)
    src = header + src[:start] + serial + src[end:]
    objects = compile_objects(a.stock,a.out/'obj',{'siqs.c':src},['-I',str(HERE)])
    bridge = a.driver.read_text()
    here = 'typedef __uint128_t wide;'
    bridge = one(bridge,here,header+here+'''
uint64_t pb_total[PB_COUNT], pb_last, pb_switches;
int pb_active = -1;
static uint64_t pb_ns(uint64_t ticks) {
#ifdef __APPLE__
    return (uint64_t)(((wide)ticks * timebase.numer) / timebase.denom);
#else
    return ticks;
#endif
}''')
    at = '        count++;'
    bridge = one(bridge,at,'''        if (pb_active != -1) abort();
        fprintf(stderr, "PHASE %s %" PRIu64, hex, pb_switches);
        for (int i = 0; i < PB_COUNT; i++) {
            fprintf(stderr, " %" PRIu64, pb_ns(pb_total[i]));
            pb_total[i] = 0;
        }
        fputc('\\n',stderr);
        pb_switches = 0;
''' + at)
    diagnostic_driver = a.out/'driver.c'
    diagnostic_driver.write_text(bridge)
    inc = [HERE,a.stock/'build',*[a.stock/'tifa_factor-0.5.1/lib'/d/'include'
                                 for d in ('algo','data','utils')],
           *(p/'include' for p in (a.gmp,a.flint,a.mpfr))]
    subprocess.run(['clang','-O3','-DNDEBUG','-std=c11','-fno-vectorize','-fno-slp-vectorize',
                    *['-I'+str(p) for p in inc],diagnostic_driver,*objects,a.package/'libtifa-fast.a',
                    '-L'+str(a.flint/'lib'),'-lflint','-L'+str(a.gmp/'lib'),'-lgmp',
                    '-pthread','-lm','-o',a.out/'diagnostic'],check=True)


if __name__=='__main__':
    main()
