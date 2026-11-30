"""Build N-only PARI and expanded TIFA from the same verified 72–128-bit bridge."""
import argparse
from pathlib import Path
import subprocess
from build_variant import link
from msiqs_build import DRIVER_SHA
from tail_build import one

HERE = Path(__file__).resolve().parent
PARI_SOLVE = '''    pari_sp mark = avma;
    GEN result = factorint(uutoi((ulong)(words >> 64), (ulong)words), 0);
    int ok = typ(result) == t_MAT && lg(result) == 3
        && lg(gel(result,1)) == 3 && lg(gel(result,2)) == 3
        && equali1(gcoeff(result,1,2)) && equali1(gcoeff(result,2,2));
    if (ok) {
        GEN f = gcoeff(result,1,1), g = gcoeff(result,2,1);
        ok = signe(f) > 0 && signe(g) > 0 && expi(f) < 64 && expi(g) < 64;
        if (ok) {
            *p = itou(f);
            *q = itou(g);
            ok = valid_pair(words, *p, *q);
        }
    }
    set_avma(mark);
'''
PARI_INIT = '''    pari_init(16UL << 20, 500000);
    if (PARI_VERSION_CODE != PARI_VERSION(2,19,1) ||
        strcmp(PARI_MT_ENGINE, "single") || mt_nbthreads() != 1 ||
        factor_add_primes || factor_proven) abort();'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('stock', 'archive', 'pari', 'flint', 'gmp', 'mpfr', 'out'):
        parser.add_argument(arg, type=Path)
    a = parser.parse_args()
    common = (HERE.parent / 'hasse104/tifa_driver.c').read_text()
    for old, new in [('hex[28]', 'hex[33]'), ('%27s', '%32s'), ('bits > 104', 'bits > 128')]:
        common = one(common, old, new)
    a.out.mkdir()
    joint = a.out / 'joint.c'
    joint.write_text(common)
    if sha_bytes_as_balanced(common) != DRIVER_SHA:
        raise ValueError('unexpected common driver')
    link(a.stock, a.out / 'joint', joint, [], a.flint, a.gmp, a.mpfr, archive=a.archive)
    start = common.index('    mpz_array_t *factors =')
    end = common.index('    if (!ok) {', start)
    pari = common[:start] + PARI_SOLVE + common[end:]
    pari = one(pari, '#include <tifa_factor.h>', '#include <gmp.h>\n#include <pari/pari.h>\n#include <string.h>')
    pari = one(pari, '    flint_set_num_threads(1);', PARI_INIT + '\n    flint_set_num_threads(1);')
    pari = one(pari, '    mpz_clear(n);', '    pari_close();\n    mpz_clear(n);')
    pari = one(pari, '\\ttifa\\t', '\\tpari\\t')
    for name, source in [('pari', pari), ('pari-trace', trace_source(pari))]:
        path = a.out / (name + '.c')
        path.write_text(source)
        subprocess.run(['clang', '-O3', '-DNDEBUG', '-std=c11', '-fno-vectorize', '-fno-slp-vectorize',
                        *['-I' + str(p / 'include') for p in (a.pari, a.flint, a.gmp, a.mpfr)],
                        path, a.pari/'lib/libpari.a', '-L'+str(a.flint/'lib'), '-lflint',
                        '-L'+str(a.gmp/'lib'), '-lgmp', '-lm', '-o', a.out/name], check=True)


def trace_source(s):
    # Upstream's own messages are enabled in a separate diagnostic executable.
    s = one(s, '    pari_init(16UL << 20, 500000);',
            '    pari_init(16UL << 20, 500000);\n    sd_debug("4", d_SILENT);')
    s = one(s, '        int fallback = solve', '        fprintf(stderr,"INPUT %s\\n",hex);\n        int fallback = solve')
    return s


def sha_bytes_as_balanced(common):
    import hashlib
    balanced = one(common, 'TIFA_FACTOR_RANDOM', 'TIFA_FACTOR_BALANCED')
    return hashlib.sha256(balanced.encode()).hexdigest()


if __name__ == '__main__':
    main()
