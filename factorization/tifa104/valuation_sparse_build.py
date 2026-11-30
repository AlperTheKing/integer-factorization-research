"""Compose the sparse crossing filter with the existing scalar scanner."""
import argparse
import hashlib
from pathlib import Path
import subprocess
from build_variant import compile_objects, link
from fill_build import fill_source
from scan_build import DIGEST, RUST_FLAGS, scan_source
from tail_build import one

HERE = Path(__file__).resolve().parent


def sparse_scanner():
    scan = (HERE/'scan.rs').read_text().split('const TOP_BITS:', 1)[1]
    scan = 'const TOP_BITS:' + scan
    scan = one(scan, 'tifa_rust_word_scan(', 'tifa_sparse_word_scan(')
    scan = one(scan, '    threshold: u8,', '    threshold: u8, a: u32, b: u32, c: u32,')
    scan = one(scan, '    let limit =', '    let valuation = Valuation::new(a, b, c);\n    let limit =')
    scan = one(scan, '(words[0] | words[1] | words[2] | words[3]) & TOP_BITS',
               '(possible(words[0]) | possible(words[1]) | possible(words[2]) | possible(words[3]))')
    scan = one(scan, 'u64::from_le(word) & TOP_BITS', 'possible(u64::from_le(word))')
    scan = one(scan, '*positions.add(count) = sign * (origin + byte as i32);\n                    *bytes.add(count) = *data.add(byte);',
               '''let x = sign * (origin + byte as i32);
                    let corrected = valuation.correct(x, *data.add(byte), threshold);
                    if corrected & 128 == 0 {
                        hits &= hits - 1;
                        continue;
                    }
                    *positions.add(count) = x;
                    *bytes.add(count) = corrected;''')
    scan = one(scan, 'let value = *data.add(pos);',
               'let value = valuation.correct(sign * (origin + pos as i32), *data.add(pos), threshold);')
    scan = one(scan, 'const TOP_BITS: u64 = 0x8080_8080_8080_8080;', '')
    oracle = (HERE/'valuation.rs').read_text()
    return ((HERE/'valuation_sparse.rs').read_text() + '\n' + scan +
            '\n#[cfg(test)] mod dense {\n' + oracle + '\n}\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('stock', 'tail', 'scan', 'fill', 'out', 'gmp', 'flint', 'mpfr'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    src = (args.stock/'tifa_factor-0.5.1/lib/utils/src/siqs_sieve.c').read_bytes()
    if hashlib.sha256(src).hexdigest() != DIGEST:
        raise ValueError('unexpected TIFA source')
    boosted = scan_source(fill_source(src.decode()))
    for sign in ['1','-1']:
        old = f'''    scan_chunk(siqs_sieve->sieve->data, iend, sieve_begin, {sign},
               &siqs_sieve->scan_begin, survivors, bytes, nsurvivors,
               (unsigned char) siqs_sieve->threshold);'''
        new = f'''    siqs_poly_t *poly = siqs_sieve->poly;
    if (single_rust_fill(siqs_sieve) && poly->q2 && siqs_sieve->first_sieved >= 2 &&
            siqs_sieve->threshold > 0 && siqs_sieve->threshold < 127 &&
            mpz_sizeinbase(poly->n, 2) <= 112) {{
        extern void tifa_sparse_word_scan(unsigned char *, uint32_t, int32_t, int32_t,
            uint32_t *, int32_t *, unsigned char *, uint32_t *, uint32_t, unsigned char,
            uint32_t, uint32_t, uint32_t);
        tifa_sparse_word_scan(siqs_sieve->sieve->data, iend, sieve_begin, {sign},
            &siqs_sieve->scan_begin, survivors->data, bytes, &survivors->length,
            nsurvivors, siqs_sieve->threshold, mpz_fdiv_ui(poly->a,2304),
            mpz_fdiv_ui(poly->b,2304), mpz_fdiv_ui(poly->c,2304));
    }} else ''' + old.lstrip()
        boosted = one(boosted, old, new)
    rust = args.out/'sparse.o'
    unit = args.out/'sparse.rs'
    unit.write_text(sparse_scanner())
    for test in [True,False]:
        flags = ['--test'] if test else ['-C','panic=abort','--crate-type=lib','--emit=obj']
        subprocess.run(['rustc', *RUST_FLAGS, *flags, unit, '-o', args.out/'tests' if test else rust],check=True)
    subprocess.run([args.out/'tests'],check=True)
    driver = args.out/'balanced.c'
    driver.write_text(one((HERE.parent/'hasse104/tifa_driver.c').read_text(),
                          'TIFA_FACTOR_RANDOM','TIFA_FACTOR_BALANCED'))
    objects = compile_objects(args.stock,args.out,{'siqs_sieve.c':boosted})
    for name in ['service','counts']:
        tail = args.tail/('timed' if name=='service' else 'counts')/'siqs.c.o'
        link(args.stock,args.out/name,driver,[*objects,tail,args.scan/'scan.o',args.fill/'fill.o',
             args.tail/'tail.o',rust],args.flint,args.gmp,args.mpfr)


if __name__=='__main__':
    main()
