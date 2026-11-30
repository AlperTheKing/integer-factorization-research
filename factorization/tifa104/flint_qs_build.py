"""Build direct, scalar FLINT SIQS from the pinned upstream module and the matched driver."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tarfile
from bench import sha
from msiqs_build import DRIVER_SHA
from tail_build import one

HERE = Path(__file__).resolve().parent
REV = '7ba1360cd9a71a7a3e226c267dd713ab30e1d410'
TARBALL = '444a1f2a764da74a01ca3014e4d197bb3b1c2524c4e64af602642656e52a55cf'
SOLVE = '''    fmpz_t input;
    fmpz_factor_t result;
    fmpz_init(input);
    fmpz_set_mpz(input, n);
    fmpz_factor_init(result);
    qsieve_factor(result, input);
    int completion = complete_qs_result(words, result, p, q);
    int ok = completion != 2;
    fmpz_factor_clear(result);
    fmpz_clear(input);
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'tarball', 'flint', 'gmp', 'mpfr', 'out'):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    src = a.source.resolve()/'src'
    units = sorted((src/'qsieve').glob('*.c'))
    if len(units)!=12 or sha(a.tarball)!=TARBALL:
        raise ValueError('expected the pinned FLINT upstream tarball and 12 source units')
    with tarfile.open(a.tarball) as archive:
        for path in [*units,src/'qsieve.h']:
            expected = archive.extractfile('flint-'+REV+'/src/'+str(path.relative_to(src))).read()
            if path.read_bytes()!=expected:
                raise ValueError(f'modified FLINT source: {path}')
    body = (HERE.parent/'hasse104/tifa_driver.c').read_text()
    for old,new in [('hex[28]','hex[33]'),('%27s','%32s'),('bits > 104','bits > 128'),
                    ('TIFA_FACTOR_RANDOM','TIFA_FACTOR_BALANCED')]:
        body = one(body, old, new)
    if hashlib.sha256(body.encode()).hexdigest()!=DRIVER_SHA:
        raise ValueError('unexpected balanced 72–128-bit control')
    start = body.index('    mpz_array_t *factors =')
    stop = body.index('    if (!ok) {', start)
    body = body[:start] + SOLVE + body[stop:]
    body = one(body, '#include <tifa_factor.h>', '#include <gmp.h>\n#include <flint/qsieve.h>')
    body = one(body, 'static int solve(', '#include "flint_qs_adapter.c"\n\nstatic int solve(')
    body = one(body, '    return !ok;', '    return completion;')
    body = one(body, '    flint_set_num_threads(1);',
               '    flint_set_num_threads(1);\n    if (flint_get_num_threads() != 1) abort();')
    body = one(body, '\\ttifa\\t', '\\tflint_qs\\t')
    a.out.mkdir()
    driver = a.out/'qs_service.c'
    driver.write_text(body)
    flags = ['-O3','-DNDEBUG','-std=c11','-fno-vectorize','-fno-slp-vectorize']
    inc = ['-I'+str(p/'include') for p in (a.flint,a.gmp,a.mpfr)]
    compiler = ['clang',*flags,'-I'+str(HERE),*inc]
    objects = []
    for path in units:
        obj = a.out/(path.stem+'.o')
        subprocess.run([*compiler,'-DBUILDING_FLINT','-I'+str(src),'-c',path,'-o',obj],check=True)
        objects.append(obj)
    libs = ['-L'+str(a.flint/'lib'),'-lflint','-L'+str(a.gmp/'lib'),'-lgmp','-lm','-pthread']
    subprocess.run([*compiler,driver,*objects,*libs,'-o',a.out/'service'],check=True)
    # The helper's two recovery paths do not need rare naturally occurring partial outputs.
    subprocess.run([*compiler,HERE/'flint_qs_test.c',*objects,*libs,'-o',a.out/'test'],check=True)
    subprocess.run([a.out/'test'],check=True)


if __name__=='__main__':
    main()
