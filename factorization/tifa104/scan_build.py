"""Link the portable Rust scanner into a copy of the pinned TIFA scalar service."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

HERE = Path(__file__).resolve().parent
RUST_FLAGS = ['--edition=2021', '-O', '-C', 'target-cpu=generic',
              '-C', 'no-vectorize-loops', '-C', 'no-vectorize-slp']
DIGEST = 'a19e5fa1bae71cfe4865d69d73f1984131683b0a1b4e40bc2e6d6000ebb2bee7'
SIGNATURE = '''unsigned char *data, uint32_t end, int32_t origin, int32_t sign,
    uint32_t *begin, int32_t *positions, unsigned char *bytes, uint32_t *written,
    uint32_t capacity, unsigned char threshold'''


def scan_source(original):
    start = original.index('static inline void scan_chunk(')
    body = original.index('    int32_t*       out ', start)
    stop = original.index('\n}', body)
    return (original[:start] + f'extern void tifa_rust_word_scan({SIGNATURE});\n' +
            original[start:body] +
            '    tifa_rust_word_scan(data, iend, sieve_begin, sign, scan_begin,\n'
            '        survivors->data, bytes, &survivors->length, nsurvivors, threshold);' +
            original[stop:])


def build(stock, out, gmp, flint, mpfr, run_tests):
    stock, out = stock.resolve(), out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    commands = json.loads((stock / 'build/compile_commands.json').read_text())
    record, = [r for r in commands if r['file'].endswith('/siqs_sieve.c')]
    source = Path(record['file'])
    upstream = source.read_bytes()
    if hashlib.sha256(upstream).hexdigest() != DIGEST:
        raise ValueError('unexpected TIFA sieve source')
    base = shlex.split(record['command'])
    required = {'-fno-vectorize', '-fno-slp-vectorize', '-U__ARM_NEON', '-U__SSE2__'}
    if not required <= set(base):
        raise ValueError('need the original scalar build')

    def compile_unit(text, name):
        src, obj = out / (name + '.c'), out / (name + '.o')
        src.write_text(text)
        cc = base.copy()
        cc[cc.index('-c') + 1] = str(src)
        cc[cc.index('-o') + 1] = str(obj)
        subprocess.run(cc, cwd=record['directory'], check=True)
        return obj

    original = upstream.decode()
    patched = scan_source(original)
    patched_object = compile_unit(patched, 'sieve-rust-bridge')
    rust_object = out / 'scan.o'
    subprocess.run(['rustc', *RUST_FLAGS, '--crate-type=lib', '--emit=obj', '-C', 'panic=abort',
                    str(HERE / 'scan.rs'), '-o', str(rust_object)], check=True)
    src = source.parents[3]
    flags = ['-O3', '-DNDEBUG', *sorted(required), '-DTIFA_NO_SIEVE_GROUPS', '-DTIFA_NO_AVX512']
    includes = [stock / 'build', *(src / 'lib' / d / 'include' for d in ['algo', 'utils', 'data']),
                *(lib / 'include' for lib in [gmp, flint, mpfr])]
    archive = stock / 'build/lib/libtifa.a'
    subprocess.run([base[0], *flags, '-std=c11', *[f'-I{p}' for p in includes],
                    str(HERE.parent / 'hasse104/tifa_driver.c'), str(patched_object),
                    str(rust_object), str(archive), f'-L{flint}/lib', '-lflint',
                    f'-L{gmp}/lib', '-lgmp', '-pthread', '-lm', '-o', str(out/'service')], check=True)
    if run_tests:
        # Call the unmodified static inline upstream function from the same translation unit.
        wrapper = f'''\nvoid tifa_original_word_scan({SIGNATURE}) {{
            int32_array_t arr = {{0}};
            arr.data = positions; arr.length = *written; arr.alloced = capacity;
            scan_chunk(data, end, origin, sign, begin, &arr, bytes, capacity, threshold);
            *written = arr.length;
        }}\n'''
        oracle = compile_unit(original + wrapper, 'stock-scan-oracle')
        test = out/'scan-tests'
        subprocess.run(['rustc', *RUST_FLAGS, '--test', str(HERE/'scan_tests.rs'),
                        '-C', f'link-arg={oracle}', '-C', f'link-arg={archive}',
                        '-C', f'link-arg=-L{gmp}/lib', '-C', 'link-arg=-lgmp',
                        '-o', str(test)], check=True)
        subprocess.run([str(test), '--test-threads=1'], check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for field in ['stock', 'out', 'gmp', 'flint', 'mpfr']:
        p.add_argument(field, type=Path)
    p.add_argument('--test', action='store_true')
    a = p.parse_args()
    build(a.stock, a.out, a.gmp, a.flint, a.mpfr, a.test)
