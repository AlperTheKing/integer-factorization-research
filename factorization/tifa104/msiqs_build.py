"""Build the two unmodified embedded msiqs engines with the 72–128-bit TIFA driver."""
import argparse
from pathlib import Path
import subprocess
from bench import sha
from tail_build import one

PIN = '9aae19efead320e4848464997c29c5fea3baaef4'
DRIVER_SHA = 'e1d4f0687bd4f3b7681713944d8418ae2527bef55c4dfa2a0ae0a2392ee877ff'
WRAPPERS = {
'tiny': '''    wide f = tinysiqs128(words);
    wide g = f > 1 && f < words ? words / f : 0;
    int ok = f <= ULONG_MAX && g <= ULONG_MAX && g > 1;
    if (ok) {
        *p = (unsigned long)f;
        *q = (unsigned long)g;
        ok = valid_pair(words, *p, *q);
    }
''',
'gmp': '''    uint32_t count = 0;
    mpz_t *factors = gmp_siqs(n, &count, 0, 0);
    int ok = count == 2 && mpz_fits_ulong_p(factors[0]) && mpz_fits_ulong_p(factors[1]);
    if (ok) {
        *p = mpz_get_ui(factors[0]);
        *q = mpz_get_ui(factors[1]);
        ok = valid_pair(words, *p, *q);
    }
    gmp_siqs_free(factors, count);
'''}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('msiqs','driver','out','gmp','flint','mpfr'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    if (sha(a.driver)!=DRIVER_SHA or
        subprocess.check_output(['git','-C',a.msiqs,'rev-parse','HEAD'],text=True).strip()!=PIN):
        raise ValueError('expected the frozen 72–128-bit bridge and msiqs revision')
    subprocess.run(['git','-C',a.msiqs,'diff','--quiet',PIN,'--','embedded'],check=True)
    a.out.mkdir()
    src=a.msiqs/'embedded'
    original=a.driver.read_text()
    start=original.index('    mpz_array_t *factors =')
    end=original.index('    if (!ok) {',start)
    for name,wrapper in WRAPPERS.items():
        body=original[:start]+wrapper+original[end:]
        header='siqs.h' if name=='gmp' else 'tinysiqs128.h'
        body=one(body,'#include <tifa_factor.h>','#include <gmp.h>\n#include "'+header+'"')
        body=one(body,'\\ttifa\\t','\\t'+name+'\\t')
        path=a.out/(name+'.c')
        path.write_text(body)
        units=['siqs.c','lanczos.c','pr32_iter.c','tinyecm64.c'] if name=='gmp' else ['tinysiqs128.c']
        # The embedded GMP example explicitly recommends aligned loops.
        flags=['-falign-loops=32'] if name=='gmp' else []
        subprocess.run(['clang','-O3','-DNDEBUG','-std=c11','-fno-vectorize','-fno-slp-vectorize',
                        *flags,'-I'+str(src),*['-I'+str(x/'include') for x in (a.flint,a.gmp,a.mpfr)],
                        path,*[src/u for u in units],'-L'+str(a.flint/'lib'),'-lflint',
                        '-L'+str(a.gmp/'lib'),'-lgmp','-lm','-o',a.out/name],check=True)


if __name__=='__main__':
    main()
