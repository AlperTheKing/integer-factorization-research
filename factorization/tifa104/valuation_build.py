"""Build and instrument the bounded 2- and 3-adic sieve threshold experiment."""
import argparse
import hashlib
from pathlib import Path
import subprocess
from build_variant import compile_objects, link
from fill_build import fill_source
from scan_build import DIGEST, RUST_FLAGS, scan_source
from tail_build import one

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('stock', 'tail', 'scan', 'fill', 'out', 'gmp', 'flint', 'mpfr'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--offset', type=int, default=0, choices=(-1, 0, 1))
    args = parser.parse_args()
    args.out.mkdir()
    src = (args.stock / 'tifa_factor-0.5.1/lib/utils/src/siqs_sieve.c').read_bytes()
    if hashlib.sha256(src).hexdigest() != DIGEST:
        raise ValueError('unexpected TIFA source')
    base = scan_source(fill_source(src.decode()))
    original = '    if (!sieve->clean) {\n        TIFA_MEMSET(sieve_data, sieve->threshold, sieve_length);\n    }'
    replacement = '''    if (single_rust_fill(sieve) && poly->q2 && sieve->first_sieved >= 2 &&
            mpz_sizeinbase(poly->n, 2) <= 112) {
        extern void tifa_valuation_init(unsigned char *, uint32_t, uint32_t, uint32_t,
            uint32_t, uint32_t, uint32_t, int32_t);
        tifa_valuation_init(sieve_data, sieve_length, mpz_fdiv_ui(poly->a, 2304),
            mpz_fdiv_ui(poly->b, 2304), mpz_fdiv_ui(poly->c, 2304), sieve->threshold,
            sieve->next_chunkno_to_fill < 0, OFFSET);
    } else ''' + original.lstrip()
    candidate = one(base, original, replacement.replace('OFFSET', str(args.offset)))
    rust = args.out / 'valuation.o'
    test = args.out / 'tests'
    subprocess.run(['rustc', *RUST_FLAGS, '--test', HERE / 'valuation.rs', '-o', test], check=True)
    subprocess.run([test], check=True)
    subprocess.run(['rustc', *RUST_FLAGS, '-C', 'panic=abort', '--crate-type=lib',
                    '--emit=obj', HERE / 'valuation.rs', '-o', rust], check=True)
    driver = args.out / 'balanced.c'
    driver.write_text(one((HERE.parent/'hasse104/tifa_driver.c').read_text(),
                          'TIFA_FACTOR_RANDOM', 'TIFA_FACTOR_BALANCED'))
    for name, body, counts in [('service', candidate, False), ('counts', candidate, True),
                               ('base-counts', base, True)]:
        if counts:
            anchor = '__attribute__((aligned(64))) ecode_t\nfill_sieve_chunk('
            body = one(body, anchor, '''static unsigned long long measured_positions, measured_halves;
__attribute__((destructor)) static void position_counts(void) {
    fprintf(stderr, "positions=%llu halves=%llu\\n", measured_positions, measured_halves);
}
''' + anchor)
            body = one(body, '    sieve->clean = false;', '''    measured_positions += (unsigned long long)iend + 1;
    measured_halves++;
    sieve->clean = false;''')
        objects = compile_objects(args.stock, args.out/('obj-'+name), {'siqs_sieve.c': body})
        objects.extend([args.tail/('counts' if counts else 'timed')/'siqs.c.o',
                        args.scan/'scan.o', args.fill/'fill.o', args.tail/'tail.o'])
        if name != 'base-counts':
            objects.append(rust)
        link(args.stock, args.out/name, driver, objects, args.flint, args.gmp, args.mpfr)


if __name__ == '__main__':
    main()
