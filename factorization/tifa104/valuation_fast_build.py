"""Build the scalar dense valuation prototype from the pinned offset-zero build."""
import argparse
import hashlib
from pathlib import Path
import subprocess

from build_variant import compile_objects, link
from scan_build import RUST_FLAGS
from tail_build import one

HERE = Path(__file__).resolve().parent
INPUTS = {
    'service': '7f205fa5830bd349211aae7b891c5677032d29f2b0a84081816b2738b950bf6f',
    'counts': '171b29f9bd13c92c765e672fcb7c9dd090d0c4660f976797e5e8ec7b32dff1a3',
}


def patched(source):
    anchor = 'siqs_sieve_t* alloc_siqs_sieve(mpz_t n,'
    source = one(source, anchor, '''typedef struct {
    uint32_t key;
    unsigned char negative[576];
} valuation_cache;
static valuation_cache *get_valuation(siqs_sieve_t *s) {
    return (valuation_cache *)(single_counts(s) + s->poly->factor_base->length);
}
extern void tifa_fast_valuation_build(unsigned char *, uint32_t, unsigned char *,
            uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
extern void tifa_fast_valuation_repeat(unsigned char *, uint32_t, const unsigned char *);
#ifdef CHECK_PERIOD
extern void tifa_valuation_init(unsigned char *, uint32_t, uint32_t, uint32_t,
            uint32_t, uint32_t, uint32_t, int32_t);
static unsigned long long checked_bytes[2], checked_chunks[2], cached_halves;
__attribute__((destructor)) static void valuation_check_counts(void) {
    fprintf(stderr, "checked_positive=%llu/%llu checked_negative=%llu/%llu cached=%llu\\n",
        checked_chunks[0], checked_bytes[0], checked_chunks[1], checked_bytes[1], cached_halves);
}
#endif
''' + anchor)
    source = one(source, '(size_t)factor_base->length * sizeof(uint32_t) : 0',
                 '(size_t)factor_base->length * sizeof(uint32_t) + sizeof(valuation_cache) : 0')
    source = one(source, '    return sieve;', '''    if (single_rust_fill(sieve))
        get_valuation(sieve)->key = 0;
    return sieve;''')
    source = one(source, '    update_polynomial(poly);', '''    if (single_rust_fill(sieve))
        get_valuation(sieve)->key = 0;
    update_polynomial(poly);''')
    begin = source.index('        extern void tifa_valuation_init')
    end = source.index('    } else if (!sieve->clean)', begin)
    return source[:begin] + '''        valuation_cache *v = get_valuation(sieve);
        const uint32_t negative = sieve->next_chunkno_to_fill < 0;
        if (negative && v->key == sieve->threshold + 1) {
            tifa_fast_valuation_repeat(sieve_data, sieve_length, v->negative);
#ifdef CHECK_PERIOD
            cached_halves++;
#endif
        } else {
            tifa_fast_valuation_build(sieve_data, sieve_length, v->negative,
                mpz_fdiv_ui(poly->a, 2304), mpz_fdiv_ui(poly->b, 2304),
                mpz_fdiv_ui(poly->c, 2304), sieve->threshold, negative);
            v->key = sieve->threshold + 1;
        }
#ifdef CHECK_PERIOD
        unsigned char *reference = malloc(sieve_length);
        if (!reference) abort();
        tifa_valuation_init(reference, sieve_length, mpz_fdiv_ui(poly->a, 2304),
            mpz_fdiv_ui(poly->b, 2304), mpz_fdiv_ui(poly->c, 2304),
            sieve->threshold, negative, 0);
        if (memcmp(reference, sieve_data, sieve_length) != 0) abort();
        checked_bytes[negative] += sieve_length;
        checked_chunks[negative]++;
        free(reference);
#endif
''' + source[end:]


def readonly_scan(src, out):
    # The hit traversal, callback order, and partial-scan cursor stay in the
    # shared scanner. Remove its three reset writes mechanically.
    scan = (HERE/'scan.rs').read_text()
    scan = one(scan, 'tifa_rust_word_scan(', 'tifa_valuation_readonly_scan(')
    scan = one(scan, '    threshold: u8,', '    _threshold: u8,')
    for line in ('                        data.add(pos).write_bytes(threshold, byte + 1 - pos);\n',
                 '        data.add(pos).write_bytes(threshold, 32);\n',
                 '        *data.add(pos) = threshold;\n'):
        scan = one(scan, line, '')
    path = out/'valuation_readonly_scan.rs'
    path.write_text(scan)
    obj = out/'valuation_readonly_scan.o'
    subprocess.run(['rustc', *RUST_FLAGS, '-C', 'panic=abort', '--crate-type=lib',
                    '--emit=obj', path, '-o', obj], check=True)
    declare = 'extern void tifa_rust_word_scan('
    start = src.index(declare)
    end = src.index(');', start) + 2
    signature = src[start:end]
    src = one(src, signature, signature + '\n' + signature.replace(
        'tifa_rust_word_scan', 'tifa_valuation_readonly_scan'))
    old = '''    } else if (!sieve->clean) {
        TIFA_MEMSET(sieve_data, sieve->threshold, sieve_length);
    }'''
    src = one(src, old, '''    } else {
        if (single_rust_fill(sieve)) get_valuation(sieve)->key = 0;
        if (!sieve->clean) TIFA_MEMSET(sieve_data, sieve->threshold, sieve_length);
    }''')
    for sign in ('1', '-1'):
        call = f'    scan_chunk(siqs_sieve->sieve->data, iend, sieve_begin, {sign},'
        src = one(src, call, f'''    if (single_rust_fill(siqs_sieve) && get_valuation(siqs_sieve)->key) {{
        tifa_valuation_readonly_scan(siqs_sieve->sieve->data, iend, sieve_begin, {sign},
            &siqs_sieve->scan_begin, survivors->data, bytes, &survivors->length,
            nsurvivors, (unsigned char)siqs_sieve->threshold);
        return SUCCESS;
    }}
''' + call)
    return src, obj


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for field in ('stock', 'tail', 'scan', 'fill', 'reference', 'out', 'gmp', 'flint', 'mpfr'):
        p.add_argument(field, type=Path)
    p.add_argument('--read-only-scan', action='store_true')
    a = p.parse_args()
    a.out.mkdir()
    tests = a.out/'tests'
    rust = a.out/'valuation_fast.o'
    rustc = ['rustc', *RUST_FLAGS]
    subprocess.run([*rustc, '--test', HERE/'valuation_fast.rs', '-o', tests], check=True)
    subprocess.run([tests], check=True)
    subprocess.run([*rustc, '-C', 'panic=abort', '--crate-type=lib', '--emit=obj',
                    HERE/'valuation_fast.rs', '-o', rust], check=True)
    for name, upstream in [('service', 'service'), ('check', 'counts')]:
        base = (a.reference/('obj-'+upstream)/'siqs_sieve.c').read_bytes()
        if hashlib.sha256(base).hexdigest() != INPUTS[upstream]:
            raise ValueError('expected the pinned direct offset-zero bridge')
        check = name == 'check'
        src = patched(base.decode())
        if a.read_only_scan:
            src, readonly_object = readonly_scan(src, a.out)
        objects = compile_objects(a.stock, a.out/('obj-'+name),
            {'siqs_sieve.c': src}, ['-DCHECK_PERIOD'] if check else [])
        objects += [a.tail/('counts' if check else 'timed')/'siqs.c.o',
                    a.scan/'scan.o', a.fill/'fill.o', a.tail/'tail.o', rust]
        if a.read_only_scan:
            objects.append(readonly_object)
        if check:
            objects += [a.reference/'valuation.o']
        link(a.stock, a.out/name, a.reference/'balanced.c', objects, a.flint, a.gmp, a.mpfr)


if __name__ == '__main__':
    main()
