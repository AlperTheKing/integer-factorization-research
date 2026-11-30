"""Integrate a dyadic leading factor in the retained scalar TIFA 0.5.2 solver."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tifa104"))
from build_variant import compile_objects, source_root
from tail_build import one

HEADER = """
#include <stdint.h>
extern uint32_t dyadic_b_shift(uint32_t discriminant, uint32_t b, uint32_t a, uint32_t e);
static inline unsigned dyadic_level(mpz_srcptr n) {
    const size_t bits = mpz_sizeinbase(n, 2);
    return (bits >= 70 && bits <= 136) ? DYADIC_LEVEL : 1;
}
"""


def patch(poly, sieve, siqs, qa):
    marker = 'static void choose_a(siqs_poly_t* const poly);'
    poly = one(poly, marker, HEADER + marker)
    marker = '    poly->npolys = 1U << MIN(poly->nprimes_in_a - 1, 30);'
    poly = one(poly, marker, marker + """
    if (poly->q2 && dyadic_level(n) >= 2)
        poly->npolys = 1U << MIN(poly->nprimes_in_a, 30);
""")
    marker = '        mpz_divexact_ui(Bl->data[l], a, curprime);'
    poly = one(poly, marker, marker + """
        if (poly->q2)
            mpz_mul_2exp(Bl->data[l], Bl->data[l], dyadic_level(poly->n) - 1);
""")
    marker = '    if (poly->q2 && mpz_even_p(b)) {'
    poly = one(poly, marker, """    if (poly->q2 && dyadic_level(poly->n) >= 2) {
        unsigned e = dyadic_level(poly->n);
        unsigned mask = (1U << e) - 1;
        unsigned t = dyadic_b_shift(mpz_get_ui(poly->n) & (2*mask+1),
                                    mpz_get_ui(b) & mask, mpz_get_ui(a) & mask, e);
        mpz_addmul_ui(b, a, t);
    } else """ + marker.lstrip())
    marker = '''                const uint64_t a2 = 2 * (uint64_t) amodp[k];
                amodp[k] = (uint32_t) ((a2 >= p[k]) ? a2 - p[k] : a2);'''
    poly = one(poly, marker, '''                const uint64_t scaled = (uint64_t)amodp[k] << dyadic_level(poly->n);
                amodp[k] = mod_pre(scaled, p[k], m);''')
    # The header requires GMP types. Insert it after the include block.
    anchor = 'static '
    index = sieve.index(anchor, sieve.index('#include "siqs_sieve.h"'))
    sieve = sieve[:index] + HEADER + sieve[index:]
    sieve = one(sieve, 'mpz_fdiv_q_2exp(target_a, target_a, 1);',
                'mpz_fdiv_q_2exp(target_a, target_a, dyadic_level(n));')
    anchor = '#include "siqs_sieve.h"'
    siqs = one(siqs, anchor, anchor + '\n' + HEADER)
    marker = 'const int32_t xmul = context->sieve->poly->q2 ? 2 : 1;'
    siqs = one(siqs, marker, '''const int32_t xmul = context->sieve->poly->q2 ?
            (1 << dyadic_level(context->sieve->poly->n)) : 1;''')
    if qa:
        check=(HERE / 'native_check.h').read_text()
        hook='static void choose_a(siqs_poly_t* const poly);'
        poly=one(poly,hook,check+'\n'+hook)
        for marker in ('    poly->polyno = 1;\n    \n  clean_and_return:', '    poly->polyno++;'):
            poly=one(poly,marker,'    dyadic_verify(poly);\n'+marker)
    return {"siqs_poly.c":poly, "siqs_sieve.c":sieve, "siqs.c":siqs}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build(args):
    stock = args.stock.resolve()
    src = source_root(stock) / 'lib/utils/src/siqs_poly.c'
    siqs = args.retained / 'siqs.c'
    sieve = args.expanded / 'siqs_sieve.c'
    lib = args.retained / 'libtifa-root-product.a'
    expected = {src: 'f11d7a24cafcaf964954736b092210ef3b1b7f03a636d9f4a28ff8ed87c89406',
                siqs: '8f30a9670ecad1eb18534308769ed7cba9081f78e7d08d5acb4d205b5c266b8d',
                sieve: '3b45eff45681546d5584cb51f4e3faff09db6411adb82ff72ac42b68f0685330'}
    if any(digest(path) != value for path,value in expected.items()):
        raise ValueError('native polynomial, retained SIQS or expanded sieve source changed')
    for path,archive in ((siqs,lib),(sieve,lib)):
        if subprocess.check_output(['ar','p',archive,path.name+'.o']) != (path.parent/(path.name+'.o')).read_bytes():
            raise ValueError(f'{path.name} does not match the archive object')
    refs = json.loads((args.references/'build.json').read_text())
    command = next(cmd for cmd in refs['commands'] if cmd[-1].endswith('/retained.dylib'))
    if digest(lib) != refs['input_archives'][1]:
        raise ValueError('input archive differs from the scalar reference')
    tmp=args.out.resolve()
    tmp.mkdir(parents=True,exist_ok=True)
    rust=tmp/'native.o'
    subprocess.run(['rustc','--edition=2021','-C','opt-level=3','-C','panic=abort',
                    '-C','target-cpu=generic','-C','no-vectorize-loops','-C','no-vectorize-slp',
                    '--crate-type=lib','--emit=obj',HERE/'native.rs','-o',rust],check=True)
    sources=patch(src.read_text(),sieve.read_text(),siqs.read_text(),args.qa)
    for level in args.levels:
        work=tmp/f'e{level}'
        selected = sources if level else {"siqs_poly.c":src.read_text(),
                                            "siqs_sieve.c":sieve.read_text(), "siqs.c":siqs.read_text()}
        objects=compile_objects(stock, work, selected,[f'-DDYADIC_LEVEL={level}'])
        if level == 0:
            for obj in objects:
                member=subprocess.check_output(['ar','p',lib,obj.name])
                if member != obj.read_bytes():
                    raise ValueError(f'control does not reproduce archive object {obj.name}')
        baseline=list(command)
        bridge=baseline.index(next(x for x in baseline if x.endswith('/parallel_ref.c')))
        baseline[bridge]=str(HERE.parent/'parallel_ref.c')
        baseline[bridge+1:bridge+2]=[*map(str,objects),str(rust),str(lib.resolve())]
        output=work/'retained.dylib'
        baseline[-1]=str(output)
        subprocess.run(baseline,check=True)
        print(f'{level}\t{digest(output)}\t{output}',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('stock','expanded','retained','references','out'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--levels',type=int,choices=(0,2,3,4),nargs='+',default=[0,2,3,4])
    parser.add_argument('--qa',action='store_true')
    build(parser.parse_args())
