"""Build a scalar TIFA 0.5.1 diagnostic for the archived SIQS half order."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'tifa104'))
from bench import sha
from build_variant import compile_objects, link
from tail_build import one


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('stock', 'package', 'driver', 'gmp', 'flint', 'mpfr', 'output'):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    source = a.package / 'siqs.c'
    sieve = a.package / 'siqs_sieve.c'
    if (sha(source), sha(sieve), sha(a.driver)) != (
        'b2271596756ae45ce56f2129d497eaaa89bc27cd60b7eb8691c5bcc1fe7d776e',
        '3b45eff45681546d5584cb51f4e3faff09db6411adb82ff72ac42b68f0685330',
        'e1d4f0687bd4f3b7681713944d8418ae2527bef55c4dfa2a0ae0a2392ee877ff'):
        raise ValueError('the archived package sources and driver are required')
    a.output.mkdir(parents=True, exist_ok=True)
    sig = 'static ecode_t collect_relations(siqs_context_t* const context) {'
    body = one(source.read_text(), sig, sig + '\n' + (HERE / 'prefix_loop.h').read_text())
    objs = compile_objects(a.stock, a.output / 'obj', {'siqs.c': body})
    driver = one(a.driver.read_text(), 'static int valid_pair(',
                 (HERE / 'prefix_driver.h').read_text() + '\nstatic int valid_pair(')
    driver = one(driver, '    flint_set_num_threads(1);',
                 '    prefix_load_a4();\n    flint_set_num_threads(1);')
    driver = one(driver, '%32s %lx %lx", &seed,&id,&bits,hex,&expected_p,&expected_q) != 6',
                 '%32s %lx %lx %u", &seed,&id,&bits,hex,&expected_p,&expected_q,&prefix_target) != 7')
    driver = one(driver, '        int fallback = solve', '''        prefix_start = wall;
        prefix_before_fills = prefix_after_fills = 0;
        int fallback = solve''')
    driver = one(driver, '        wall = nanos', '''        uint64_t a4_begin = nanos(CLOCK_MONOTONIC);
        int lp = prefix_a4(0,p);
        int lq = prefix_a4(0,q);
        uint64_t a4_end = nanos(CLOCK_MONOTONIC);
        if ((lp != 1 && lp != 2) || (lq != 1 && lq != 2)) abort();
        wall = nanos''')
    driver = one(driver, '        count++;', '''        if (prefix_target && !prefix_after_fills) abort();
        fprintf(stderr, "T %s %u %" PRIu64 " %" PRIu64 " %" PRIu64 "\\n", hex, prefix_target,
                prefix_target ? prefix_before_fills-prefix_start : 0,
                prefix_target ? prefix_after_fills-prefix_before_fills : 0, a4_end-a4_begin);
        count++;''')
    (a.output / 'driver.c').write_text(driver)
    link(a.stock, a.output / 'prefix', a.output / 'driver.c', objs, a.flint, a.gmp, a.mpfr,
         archive=a.package / 'libtifa-fast.a')


if __name__ == '__main__':
    main()
