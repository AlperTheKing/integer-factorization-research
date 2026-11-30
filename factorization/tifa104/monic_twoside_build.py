"""Compile the scalar monic two-large-prime prefix and a matched complete-service driver."""
import argparse
import os
from pathlib import Path
import subprocess

from build_variant import link
from tail_build import one

HERE = Path(__file__).resolve().parent


def constants(out):
    primes = [n for n in range(3, 16_385, 2) if all(n % j for j in range(3, 1 + int(n**0.5), 2))]
    entries = []
    for p in primes:
        odd, s = p - 1, 0
        while odd % 2 == 0:
            s += 1
            odd //= 2
        z = 2
        while pow(z, (p - 1) // 2, p) == 1:
            z += 1
        inv = pow(p, -1, 1 << 64)
        entries.append(f'Prime{{p:{p},inverse:{inv},odd:{odd},s:{s},c:{pow(z, odd, p)}}},')
    out.write_text('static PRIMES: &[Prime] = &[\n' + '\n'.join(entries) + '\n];\n')


def build(a):
    a.out.mkdir(parents=True, exist_ok=False)
    constants(a.out / 'prime_constants.rs')
    lib = a.out / 'libmonic.a'
    flags = ['--edition=2021', '-C','opt-level=3','-C','target-cpu=generic',
             '-C','no-vectorize-loops','-C','no-vectorize-slp','-C','panic=abort']
    subprocess.run(['rustc',*flags,'--crate-type=staticlib',HERE/'monic_twoside.rs','-o',lib],
                   env=dict(os.environ,MONIC_BUILD=str(a.out)),check=True)
    audit = a.out/'libmonic-audit.a'
    subprocess.run(['rustc',*flags,'--cfg','relation_audit','--crate-type=staticlib',HERE/'monic_twoside.rs','-o',audit],
                   env=dict(os.environ,MONIC_BUILD=str(a.out)),check=True)
    source = a.driver.read_text()
    native = a.out / 'base'
    link(a.stock,native,a.driver,[],a.flint,a.gmp,a.mpfr,archive=a.archive)
    source = one(source, '/* Only n reaches', (HERE/'monic_twoside_bridge.c').read_text()+'\n/* Only n reaches')
    anchor = '        int fallback = solve(n, words, &p, &q);'
    source = one(source,anchor,'''        uint64_t divisor = monic_factor(words, words >> 64, MULTIPOLY);
        int fallback = 0;
        int from_probe = divisor > 1 && words % divisor == 0 && words/divisor <= ULONG_MAX;
        if (from_probe) {
            p = divisor;
            q = (unsigned long)(words/divisor);
            from_probe = valid_pair(words,p,q);
            if (p > q) { unsigned long swap = p; p = q; q = swap; }
        }
        if (!from_probe) fallback = solve(n, words, &p, &q);''')
    source = one(source,'        if (p != expected_p || q != expected_q) abort();',
                 '''        if (p != expected_p || q != expected_q) abort();
        fprintf(stderr,"%s %d %u %u %u\\n",hex,from_probe,monic_work(0),monic_work(1),monic_work(2));''')
    for name,mode in [('monic',0),('multiple',1)]:
        driver = a.out / (name+'-driver.c')
        driver.write_text(source.replace('MULTIPOLY', str(mode)))
        link(a.stock,a.out/name,driver,[lib],a.flint,a.gmp,a.mpfr,archive=a.archive)
        link(a.stock,a.out/(name+'-audit'),driver,[audit],a.flint,a.gmp,a.mpfr,archive=a.archive)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('stock','archive','driver','flint','gmp','mpfr','out'):
        parser.add_argument(k,type=lambda v:Path(v).resolve())
    build(parser.parse_args())
