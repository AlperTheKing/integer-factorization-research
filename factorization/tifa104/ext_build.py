"""Widen only the verified scalar benchmark bridge. Optionally trace actual sieve selection."""
import argparse
from pathlib import Path
from build_variant import compile_objects, link


def change(body, old, new):
    assert body.count(old) == 1, old
    return body.replace(old, new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('stock', 'merged', 'tail', 'scan', 'fill', 'gmp', 'flint', 'mpfr', 'out'):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    a.out.mkdir()
    bridge = (a.merged / 'driver-balanced.c').read_text()
    canonical = (Path(__file__).resolve().parents[1] / 'hasse104/tifa_driver.c').read_text()
    assert bridge == change(canonical, 'TIFA_FACTOR_RANDOM', 'TIFA_FACTOR_BALANCED')
    for old, new in [('hex[28]', 'hex[33]'), ('%27s', '%32s'), ('bits > 104', 'bits > 128')]:
        bridge = change(bridge, old, new)
    objects = [a.merged/'siqs_sieve.c.o', a.tail/'timed/siqs.c.o',
               a.scan/'scan.o', a.fill/'fill.o', a.tail/'tail.o']
    driver = a.out/'driver.c'
    driver.write_text(bridge)
    for engine, additions in [('stock', []), ('merged', objects)]:
        link(a.stock, a.out/engine, driver, additions, a.flint, a.gmp, a.mpfr)
    # Keep measurement instrumentation out of both timed engines.
    source = (a.merged/'siqs_sieve.c').read_text()
    source = change(source, '    return sieve;', '''
    fprintf(stderr, "SIEVE %u %u %u %u %u\\n", fblen, sieve->nchunks,
        (unsigned)sieve->use_buckets, sieve->chunk_size, (unsigned)single_rust_fill(sieve));
    return sieve;''')
    start = '        uint64_t cpu = nanos(CLOCK_THREAD_CPUTIME_ID);'
    diag = a.out/'trace.c'
    diag.write_text(change(bridge, start, '        fprintf(stderr,"INPUT %s\\n",hex);\n' + start))
    traced = compile_objects(a.stock, a.out/'trace', {'siqs_sieve.c':source})
    link(a.stock, a.out/'diagnostic', diag, traced+objects[1:], a.flint,a.gmp,a.mpfr)


if __name__ == '__main__':
    main()
