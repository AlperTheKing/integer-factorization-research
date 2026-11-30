"""Exercise the same one-chunk fill algorithm on larger factor bases."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import subprocess
from build_variant import compile_objects, link
from fill_build import fill_source
from scan_build import DIGEST, RUST_FLAGS, scan_source
from tail_build import one

HERE = Path(__file__).resolve().parent
LIMIT = 1024


def wide_sieve(source, live=False):
    return one(scan_source(fill_source(source, live)), '#define RUST_SINGLE_MAX_BASE 256U',
               f'#define RUST_SINGLE_MAX_BASE {LIMIT}U')


def wide_rust():
    return one((HERE/'fill.rs').read_text(), 'const MAX_BASE: usize = 256;',
               f'const MAX_BASE: usize = {LIMIT};')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('stock','ext','tail','scan','gmp','flint','mpfr','out','validation_panel'):
        parser.add_argument(k, type=Path)
    a = parser.parse_args()
    a.out.mkdir()
    path = a.stock/'tifa_factor-0.5.1/lib/utils/src/siqs_sieve.c'
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('unexpected TIFA source')
    original = path.read_text()
    fill = a.out/'fill.rs'
    fill.write_text(wide_rust())
    obj = a.out/'fill.o'
    subprocess.run(['rustc', *RUST_FLAGS, '--crate-type=lib', '--emit=obj',
                    '-C','panic=abort', fill, '-o', obj],check=True)
    unit = (HERE/'fill_tests.rs').read_text()
    for old,new in [('primes.len() == 256',f'primes.len() == {LIMIT}'),
                    ('next() % 256',f'next() % {LIMIT}'),('[255; 256]',f'[255; {LIMIT}]')]:
        unit = one(unit,old,new)
    tests = a.out/'fill_tests.rs'
    tests.write_text(unit)
    wrapper = '''
void tifa_stock_fill_range(unsigned char *data, uint32_t width, const uint32_t *primes,
                           const unsigned char *logs, int32_t *s1, int32_t *s2,
                           uint32_t from, uint32_t to) {
    sieve_primes(data, width - 1, width, primes, logs, s1, s2, from, to);
}
'''
    oracle, = compile_objects(a.stock,a.out/'oracle',{'siqs_sieve.c':original+wrapper})
    subprocess.run(['rustc', *RUST_FLAGS, '--test', tests, '-C', f'link-arg={oracle}',
                    '-C', f'link-arg={a.stock}/build/lib/libtifa.a','-C',f'link-arg=-L{a.gmp}/lib',
                    '-C','link-arg=-lgmp','-o',a.out/'tests'],check=True)
    subprocess.run([a.out/'tests','--test-threads=1'],check=True)
    shared = [a.tail/'timed/siqs.c.o',a.scan/'scan.o',obj,a.tail/'tail.o']
    for name,live in [('service',False),('diagnostic',True)]:
        body = wide_sieve(original,live)
        objects = compile_objects(a.stock,a.out/('obj-'+name),{'siqs_sieve.c':body})
        link(a.stock,a.out/name,a.ext/'driver.c',objects+shared,a.flint,a.gmp,a.mpfr)
    payload = a.validation_panel.read_text()
    checked = subprocess.run([a.out/'diagnostic'],input=payload,text=True,
                             capture_output=True,check=True,timeout=90)
    expected = csv.DictReader(io.StringIO(payload),delimiter='\t')
    actual = csv.DictReader(io.StringIO(checked.stdout),delimiter='\t')
    for x,y in zip(expected,actual,strict=True):
        if any(x[k]!=y[k] for k in x) or y['fallback']!='0':
            raise ValueError('factor labels or fallback differ')
    widths = []
    for line in checked.stderr.splitlines():
        tag,width = line.split()
        if tag!='MATCH':
            raise ValueError(line)
        widths.append(int(width))
    if not widths:
        raise ValueError('no widened sieve checked')
    print(f'{len(widths)} halves, {sum(widths)} score bytes matched the upstream C sieve')


if __name__=='__main__':
    main()
