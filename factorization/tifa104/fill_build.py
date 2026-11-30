"""Link the single-chunk Rust sieve into the pinned generic TIFA binary."""
import argparse
import hashlib
import csv
import io
from pathlib import Path
import subprocess
from build_variant import compile_objects, link

HERE = Path(__file__).resolve().parent
DIGEST = 'a19e5fa1bae71cfe4865d69d73f1984131683b0a1b4e40bc2e6d6000ebb2bee7'
RUST = ['rustc', '--edition=2021', '-O', '-C', 'target-cpu=generic', '-C',
        'no-vectorize-loops', '-C', 'no-vectorize-slp']
HOOKS = '''
#define RUST_SINGLE_MAX_BASE 256U
extern void tifa_fill_counts(uint32_t*, const uint32_t*, uint32_t, uint32_t);
extern void tifa_rust_fill_single(unsigned char*, uint32_t, const uint32_t*,
          const unsigned char*, const int32_t*, const int32_t*, const uint32_t*,
          uint32_t, uint32_t, const uint32_t*, uint32_t);
_Static_assert(sizeof(siqs_sieve_t) % _Alignof(uint32_t) == 0, "trailing counts alignment");
static bool single_rust_fill(const siqs_sieve_t *s) {
    return s->nchunks == 1 && !s->use_buckets &&
           s->poly->factor_base->length <= RUST_SINGLE_MAX_BASE;
}
static uint32_t *single_counts(siqs_sieve_t *s) { return (uint32_t *)(s + 1); }
'''


def fill_source(original, check_live=False):
    src = original
    def patch(before, after):
        nonlocal src
        if src.count(before) != 1: raise ValueError(before)
        src = src.replace(before, after)
    anchor = 'siqs_sieve_t* alloc_siqs_sieve(mpz_t n,'
    patch(anchor, HOOKS + '\n' + anchor)
    patch('tifa_malloc(sizeof(siqs_sieve_t));',
          'tifa_malloc(sizeof(siqs_sieve_t) +\n        (factor_base->length <= RUST_SINGLE_MAX_BASE ? (size_t)factor_base->length * sizeof(uint32_t) : 0));')
    patch('    return sieve;', '''    if (single_rust_fill(sieve))
        tifa_fill_counts(single_counts(sieve), factor_base->data, fblen, sieve->chunk_size);
    return sieve;''')
    mark = '    const uint32_t* const avoid = poly->idx_of_a;'
    patch(mark, '''    if (single_rust_fill(sieve)) {
        tifa_rust_fill_single(sieve_data, sieve_length, fbdata, log_primes->data,
            sol1data, sol2data, single_counts(sieve), sieve->nprimes_no_buckets,
            sieve->first_sieved, poly->idx_of_a, nprimes_in_a);
        STOP_EXTRA_TIMER(fill);
        return SUCCESS;
    }
''' + mark)
    if check_live:
        anchor = '        tifa_rust_fill_single(sieve_data, sieve_length, fbdata,'
        diagnostic = """        const uint32_t nf = sieve->nprimes_no_buckets;
        unsigned char *expected = malloc((size_t)sieve_length + SIEVE_SLACK);
        if (!expected) abort();
        memcpy(expected, sieve_data, sieve_length);
        memset(expected + sieve_length, 0, SIEVE_SLACK);
        int32_t check1[RUST_SINGLE_MAX_BASE], check2[RUST_SINGLE_MAX_BASE];
        memcpy(check1, sol1data, (size_t)nf * sizeof(int32_t));
        memcpy(check2, sol2data, (size_t)nf * sizeof(int32_t));
        uint32_t lo = sieve->first_sieved;
        for (uint32_t i = lo; i < nf; i++) {
            bool skip = false;
            for (uint32_t j = 0; j < nprimes_in_a; j++)
                skip |= i == poly->idx_of_a[j];
            if (skip) {
                if (lo < i) sieve_primes(expected, iend, sieve_length, fbdata,
                                         log_primes->data, check1, check2, lo, i);
                lo = i + 1;
            }
        }
        if (lo < nf) sieve_primes(expected, iend, sieve_length, fbdata,
                                 log_primes->data, check1, check2, lo, nf);
"""
        patch(anchor, diagnostic + anchor)
        end = '            sieve->first_sieved, poly->idx_of_a, nprimes_in_a);'
        patch(end, end + """
        if (memcmp(expected, sieve_data, sieve_length)) abort();
        free(expected);
        fprintf(stderr, "MATCH %u\\n", sieve_length);
""")
    return src


def build(a):
    a.out.mkdir(parents=True, exist_ok=False)
    stock = a.stock / 'tifa_factor-0.5.1/lib/utils/src/siqs_sieve.c'
    assert hashlib.sha256(stock.read_bytes()).hexdigest() == DIGEST
    original = stock.read_text()
    src = fill_source(original, a.check_live)
    objects = compile_objects(a.stock, a.out, {'siqs_sieve.c': src})
    rust = a.out / 'fill.o'
    subprocess.run([*RUST, '--crate-type=lib', '--emit=obj', '-C', 'panic=abort',
                    str(HERE/'fill.rs'), '-o', str(rust)], check=True)
    link(a.stock, a.out/'service', HERE.parent/'hasse104/tifa_driver.c', [*objects,rust],
         a.flint, a.gmp,a.mpfr)
    if a.check_live:
        payload = a.check_live.read_text()
        run = subprocess.run([str((a.out/'service').resolve())], input=payload,
                             capture_output=True, text=True, check=True)
        labels = list(csv.DictReader(io.StringIO(payload), delimiter='\t'))
        answers = list(csv.DictReader(io.StringIO(run.stdout), delimiter='\t'))
        assert len(answers) == len(labels)
        for row, answer in zip(labels, answers):
            assert all(row[k] == answer[k] for k in ['n_hex','p_hex','q_hex'])
            assert answer['fallback'] == '0'
        widths = []
        for msg in run.stderr.splitlines():
            tag, width = msg.split()
            assert tag == 'MATCH'
            widths.append(int(width))
        assert widths
        print(f'{len(answers)} factorizations, {len(widths)} chunks, {sum(widths)} exact score bytes')
    if a.test:
        oracle = '''
void tifa_stock_fill_range(unsigned char *data, uint32_t width, const uint32_t *primes,
       const unsigned char *logs, int32_t *s1, int32_t *s2, uint32_t from, uint32_t to) {
    sieve_primes(data, width - 1, width, primes, logs, s1, s2, from, to);
}
'''
        oracle_obj, = compile_objects(a.stock,a.out/'oracle',{'siqs_sieve.c':original+oracle})
        test = a.out/'fill-tests'
        subprocess.run([*RUST,'--test',str(HERE/'fill_tests.rs'),'-C',f'link-arg={oracle_obj}',
                        '-C',f'link-arg={a.stock}/build/lib/libtifa.a','-C',f'link-arg=-L{a.gmp}/lib',
                        '-C','link-arg=-lgmp','-o',str(test)],check=True)
        subprocess.run([str(test),'--test-threads=1'],check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for field in ['stock','out','gmp','flint','mpfr']:
        p.add_argument(field,type=Path)
    p.add_argument('--test',action='store_true')
    p.add_argument('--check-live',type=Path,metavar='MANIFEST')
    build(p.parse_args())
