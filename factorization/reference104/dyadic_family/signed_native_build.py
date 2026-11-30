"""Build positive, negative and geometry-scored signed native SIQS solvers."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TIFA = HERE.parents[1] / 'tifa104'
sys.path.insert(0,str(TIFA))
from build_variant import compile_objects, source_root
from tail_build import one
from native_build import digest


def sources(args):
    src=source_root(args.stock) / 'lib/utils/src'
    raw_funcs=(src/'funcs.c').read_text()
    poly=(src/'siqs_poly.c').read_text()
    sieve=(args.expanded/'siqs_sieve.c').read_text()
    siqs=(args.retained/'siqs.c').read_text()
    original={'funcs.c':raw_funcs, 'siqs_poly.c':poly, 'siqs_sieve.c':sieve, 'siqs.c':siqs}
    start=raw_funcs.index('uint32_t ks_multiplier_with_residues(const mpz_t n, const uint32_t size_base,')
    end=raw_funcs.index('    //',start)
    original_header=raw_funcs[start:end]
    scored_header=original_header.replace('ks_multiplier_with_residues', 'signed_ks_score').replace(
        'uint32_t* const nprimes_out) {','uint32_t* const nprimes_out, double *ks_score) {')
    assert original_header!=scored_header and 'double *ks_score' in scored_header
    funcs=one(raw_funcs,original_header,scored_header)
    funcs=one(funcs,'    *nprimes_out = nprimes;','    if (ks_score) *ks_score = bestscore;\n    *nprimes_out = nprimes;')
    pos=funcs.index('    *nprimes_out = nprimes;')
    loc=funcs.index('\n}',pos)+2
    funcs=funcs[:loc]+'\n'+original_header+'''    return signed_ks_score(n, size_base, nmodp, legendre_kn, nprimes_out, NULL);
}
'''+funcs[loc:]
    start=siqs.index('    context->multiplier = ks_multiplier_with_residues(')
    end=siqs.index('    //',start)
    siqs=siqs[:start]+'''    int sign = signed_native_pick(context->n, context->factor_base->alloced,
                                &context->multiplier, nmodp_known, legendre_known, &nknown);
    mpz_mul_ui(context->kn, context->n, context->multiplier);
    if (sign < 0) mpz_neg(context->kn, context->kn);
'''+siqs[end:]
    loc='static ecode_t init_siqs_context(factoring_machine_t* const machine) {'
    siqs=one(siqs,loc,(HERE/'signed_native_pick.h').read_text()+'\n'+loc)
    replacement='''    mpz_abs(target_a, n);
    mpz_sqrt(target_a, target_a);
    unsigned scale = (mpz_sgn(n) < 0) ? 2331U : 1543U;
    mpz_mul_ui(target_a, target_a, scale);
    mpz_fdiv_q_ui(target_a, target_a, 1000);'''
    # The scale decision has to use N's width, not the width of kN:
    # carry the input's domain choice from the context into both allocations.
    # Keeping the sign in the GMP operand also preserves all Hensel lifts.
    marker='mpz_mul_ui(target_a, n, 2);\n    mpz_sqrt(target_a, target_a);'
    # A distinct exported entry shares the same implementation with the stock wrapper.
    sig='siqs_sieve_t* alloc_siqs_sieve('
    start=sieve.index(sig)
    end=sieve.index('{',start)
    header=sieve[start:end]
    sigpos=header.rfind(')')
    assert sigpos>0
    signed_header=header[:sigpos]+', bool geometry'+header[sigpos:]
    signed_header=signed_header.replace('alloc_siqs_sieve(','signed_alloc_siqs_sieve(')
    sieve=one(sieve,header,signed_header)
    sieve=one(sieve,marker,'if (geometry) {\n'+replacement+'\n    } else {\n    '+marker+'\n    }')
    # Stock consumers outside SIQS still obtain the unmodified scale.
    sieve += '\n'+header+'{\n    return signed_alloc_siqs_sieve(n, factor_base, log_primes, sqrtm_pi, half_width, extra_primes_in_a, false);\n}\n'
    siqs=one(siqs,loc,signed_header+';\n'+loc)
    # Native sources have two allocations, for the coordinator and the extra workers.
    if siqs.count('= alloc_siqs_sieve(')!=2:
        raise ValueError('unexpected native constructors')
    siqs=siqs.replace('= alloc_siqs_sieve(', '= signed_alloc_siqs_sieve(')
    siqs,nsub=re.subn(r'(context->sieve\s*= signed_alloc_siqs_sieve\([^;]*?)(params->extra_primes_in_a)(\s*\);)',
                     r'\1\2, SIGN_MODE && mpz_sizeinbase(context->n,2)>=72 && mpz_sizeinbase(context->n,2)<=128\3',siqs)
    assert nsub==1
    old='main->params->extra_primes_in_a);'
    siqs=one(siqs,old,'main->params->extra_primes_in_a, SIGN_MODE && mpz_sizeinbase(main->n,2)>=72 && mpz_sizeinbase(main->n,2)<=128);')
    if args.qa:
        siqs += (HERE/'signed_native_lookup.h').read_text()
        check=(HERE/'signed_native_check.h').read_text()
        loc='static void choose_a(siqs_poly_t* const poly);'
        poly=one(poly,loc,check+'\n'+loc)
        for marker in ('    poly->polyno = 1;\n    \n  clean_and_return:', '    poly->polyno++;'):
            poly=one(poly,marker,'    signed_native_verify(poly);\n'+marker)
    return original, {'funcs.c':funcs, 'siqs_poly.c':poly, 'siqs_sieve.c':sieve, 'siqs.c':siqs}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('stock','expanded','retained','references','out'):
        ap.add_argument(name,type=Path)
    ap.add_argument('--modes',type=int,choices=(0,1,2,3),nargs='+',default=[0,1,2,3])
    ap.add_argument('--qa',action='store_true')
    args=ap.parse_args()
    original,modified=sources(args)
    manifest=json.loads((args.references/'build.json').read_text())
    base=next(cmd for cmd in manifest['commands'] if cmd[-1].endswith('/retained.dylib'))
    arc=args.retained/'libtifa-root-product.a'
    assert digest(arc)==manifest['input_archives'][1]
    assert hashlib.sha256(original['siqs.c'].encode()).hexdigest()=='8f30a9670ecad1eb18534308769ed7cba9081f78e7d08d5acb4d205b5c266b8d'
    for mode in args.modes:
        work=args.out.resolve()/f'm{mode}'
        obj=compile_objects(args.stock,work,modified if mode or args.qa else original,
                            [f'-DSIGN_MODE={mode}'])
        if mode==0 and not args.qa:
            for path in obj:
                assert path.read_bytes()==subprocess.check_output(['ar','p',arc,path.name])
        cmd=base.copy()
        i=next(i for i,x in enumerate(cmd) if x.endswith('/parallel_ref.c'))
        cmd[i:i+2]=[str(HERE.parent/'parallel_ref.c'),*map(str,obj),str(arc.resolve())]
        if args.qa:
            cmd[1:1]=['-Wl,-exported_symbol,_signed_native_choice']
        cmd[-1]=str(work/'retained.dylib')
        subprocess.run(cmd,check=True)
        print(mode,digest(Path(cmd[-1])),cmd[-1],flush=True)

if __name__=='__main__':
    main()
