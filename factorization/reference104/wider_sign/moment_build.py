"""Build the prospectively fixed quarter-moment signed SIQS candidate and its diagnostic."""
import argparse
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
from providers import HERE, compile_objects, digest, one, sources, widen


def candidate(args, qa):
    original, new = sources(SimpleNamespace(stock=args.stock,expanded=args.expanded,
                                             retained=args.retained,qa=qa))
    native=widen(new['siqs.c'])
    native=one(native,'bits >= 72 && bits <= 192','bits >= 132 && bits <= 192')
    for var in ('context','main'):
        old=f'mpz_sizeinbase({var}->n,2)>=72'
        native=one(native,old,old.replace('>=72','>=132'))
    native=one(native,'positive_score + 1.12565524633589','positive_score + 1.2080321333')
    new['siqs.c']=native
    sieve=one(new['siqs_sieve.c'],'unsigned scale = (mpz_sgn(n) < 0) ? 2331U : 1543U;',
              '''_Static_assert(sizeof(unsigned long) >= 8, "quarter-moment coefficients require 64-bit GMP words");
    unsigned long scale = (mpz_sgn(n) < 0) ? 26807812258UL : 15553661061UL;''')
    new['siqs_sieve.c']=one(sieve,'mpz_fdiv_q_ui(target_a, target_a, 1000);',
                            'mpz_fdiv_q_ui(target_a, target_a, 10000000000UL);')
    funcs=one(new['funcs.c'],'static void ks_init(void) {',
              (HERE/'moment_weights.h').read_text()+'\nstatic void ks_init(void) {')
    funcs=one(funcs,'    const double   log2  = log(2.0);','''    const double log2 = log(2.0);
    const size_t bits = mpz_sizeinbase(n,2);
    const bool quarter = ks_score && bits >= 132 && bits <= 192;
    if (quarter) pthread_once(&moment_once,moment_init);
    const double *ramified = quarter ? moment_ramified : ks_logp;
    const double *split = quarter ? moment_split : ks_logp2;''')
    old='        switch ((k * nmod8) & 7) {'
    funcs=one(funcs,old,'''        if (quarter) {
            sc += moment_two[(k * nmod8) & 7];
        } else switch ((k * nmod8) & 7) {''')
    funcs=one(funcs,'const double  w1 = ks_logp[i];','const double  w1 = ramified[i];')
    new['funcs.c']=one(funcs,'const double  w2 = ks_logp2[i];','const double  w2 = split[i];')
    return new


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path)
    for n,d in [('stock','tifa104-release052-study/stock052'),('expanded','tifa104-expanded-lib'),
                ('retained','tifa104-root-product-052-power8-v1'),('references','parallel-ref-01')]:
        ap.add_argument('--'+n,type=Path,default=Path('/private/tmp')/d)
    args=ap.parse_args()
    root=args.out.resolve()
    root.mkdir(exist_ok=True,parents=True)
    info=json.loads((args.references/'build.json').read_text())
    base=next(v for v in info['commands'] if v[-1].endswith('/retained.dylib'))
    archive=(args.retained/'libtifa-root-product.a').resolve()
    bridge=HERE.parent/'parallel_ref.c'
    assert digest(archive)==info['input_archives'][1] and digest(bridge)==info['source_sha256']
    assert digest(args.retained/'siqs.c')=='8f30a9670ecad1eb18534308769ed7cba9081f78e7d08d5acb4d205b5c266b8d'
    balanced=root/'balanced_bridge.c'
    balanced.write_text(one(bridge.read_text(),'.hint=TIFA_FACTOR_RANDOM','.hint=TIFA_FACTOR_BALANCED'))
    manifest={}
    for qa in (False,True):
        dest=root/'qa' if qa else root
        objects=compile_objects(args.stock,dest/'objects',candidate(args,qa),['-DSIGN_MODE=3'])
        for hint,src in [('general',bridge),('balanced',balanced)]:
            work=dest/hint
            work.mkdir(exist_ok=True,parents=True)
            cmd=base.copy()
            i=next(i for i,x in enumerate(cmd) if x.endswith('/parallel_ref.c'))
            cmd[i:i+2]=[str(src),*map(str,objects),str(archive)]
            if qa: cmd.insert(1,'-Wl,-exported_symbol,_signed_native_choice')
            lib=work/'retained.dylib'
            cmd[-1]=str(lib)
            subprocess.run(cmd,check=True)
            manifest[str(lib.relative_to(root))]=dict(sha256=digest(lib),cmd=cmd)
            print(lib,digest(lib),flush=True)
    (root/'build.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__':
    main()
