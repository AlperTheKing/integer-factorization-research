"""Build a full finite-base moment chooser and an untimed all-multiplier observer."""
import argparse
import math
import os
from pathlib import Path
import shutil
import subprocess

from build_variant import compile_objects, link, source_root
from fill_build import RUST
from root_product_build import link_public_cli
from tail_build import one

HERE = Path(__file__).resolve().parent

def generate_table(path):
    primes = []
    for n in range(2, 10000):
        if all(n % p for p in primes if p*p <= n):
            primes.append(n)
        if len(primes) == 1024:
            break
    ks = [k for k in range(1, 98, 2) if all(k % (p*p) for p in (3, 5, 7))]
    allowed = [sum(1 << (k//2) for k in ks if k * residue % 8 == 1) for residue in (1,3,5,7)]
    prior = [-math.log(k)/8 for k in range(1, 98, 2)] + [0.0]*15
    with path.open('w') as f:
        print(f'const ALLOWED: [u64; 4] = {allowed};', file=f)
        print(f'const PENALTY: [f64; 64] = {prior};', file=f)
        print('const PRIMES: [(u32,u64,u64,f64,f64,u32);1023] = [', file=f)
        for p in primes[1:]:
            positive = sum(1 << (k//2) for k in ks if pow(k,(p-1)//2,p)==1)
            zero = sum(1 << (k//2) for k in ks if k%p==0)
            u = math.sqrt(math.sqrt(p))
            split = math.log1p(2/(u*(u*u+u+1)))
            ram = math.log1p((u-1)/p)
            print(f'({p},{positive},{zero},{split!r},{ram!r},{(1<<64)%p}),', file=f)
        print('];', file=f)

def wrap_scoring(source, trace):
    start = '    const uint32_t nblocks = (ncand + 3) / 4;'
    end = '    uint32_t mult      = 1;'
    assert source.count(start) == source.count(end) == 1
    i, j = source.index(start), source.index(end)
    header = """    uint32_t suggested = 0;
#if GMP_NUMB_BITS == 64
    size_t width = mpz_sizeinbase(n, 2);
    if (width >= 72 && width <= 104 && !any_residue) {
        suggested = tifa_base_moment(mpz_getlimbn(n, 1), mpz_getlimbn(n, 0),
                                     size_base, legendre_n, nprimes);
    }
#endif
"""
    pre = 'extern uint32_t tifa_base_moment(uint64_t,uint64_t,uint32_t,const int8_t*,uint32_t);\n'
    body = source[:i] + header
    if trace:
        body += source[i:j]
    else:
        body += '''    if (suggested) {
        for (uint32_t kidx=0; kidx<ncand; ++kidx)
            score[kidx] = ks_mults[cand[kidx]] == suggested;
    } else {
''' + source[i:j] + '    }\n'
    body += source[j:]
    if trace:
        anchor = '    if ((mult != 1) && mpz_divisible_ui_p(n, mult)) {'
        body = one(body, anchor, '''    uint32_t ordinary = mult;
    const char* slot = getenv("TIFA_MOMENT_SLOT");
    if (slot != NULL) {
        unsigned index = (unsigned) atoi(slot);
        if (index < ncand) {
            imult = cand[index];
            mult = ks_mults[imult];
        }
    }
    gmp_fprintf(stderr, "K %Zx %u %u %u %u %u\\n",n,size_base,ncand,ordinary,suggested,mult);
''' + anchor)
    return '#include <stdio.h>\n' + one(body, 'uint32_t ks_multiplier(const mpz_t n,', pre+'uint32_t ks_multiplier(const mpz_t n,')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('stock','combined','expanded','drivers','flint','gmp','mpfr','out'):
        parser.add_argument(arg,type=lambda s:Path(s).resolve())
    a = parser.parse_args()
    a.out.mkdir()
    generate_table(a.out/'moment_table.rs')
    obj = a.out/'base_moment.o'
    subprocess.run([*RUST,'-C','panic=abort','--crate-type=lib','--emit=obj',HERE/'base_moment.rs','-o',obj],
                   env=dict(os.environ,MOMENT_TABLE_DIR=str(a.out)),check=True)
    src = source_root(a.stock)/'lib/utils/src/funcs.c'
    archive = a.combined/'libtifa-root-product.a'
    original = a.stock/'build/lib/libtifa.a'
    def member(lib,objname):
        return subprocess.check_output(['ar','p',lib,objname])
    assert member(original,'funcs.c.o') == member(archive,'funcs.c.o')
    assert member(archive,'siqs_sieve.c.o') == (a.expanded/'siqs_sieve.c.o').read_bytes()
    libs = (a.flint,a.gmp,a.mpfr)
    for mode in ('candidate','observer'):
        sources = {'funcs.c':wrap_scoring(src.read_text(), mode=='observer')}
        if mode=='observer':
            sieve = (a.expanded/'siqs_sieve.c').read_text()
            anchor = '    const uint32_t nprimes_in_a = poly->nprimes_in_a;'
            # Insert at entry to the actual filling of a chunk, after the last-chunk bound.
            tail = '        iend = sieve->endlast;\n    }'
            assert sieve.count(anchor) == 1
            idx = sieve.index(tail,sieve.index(anchor))+len(tail)
            sources['siqs_sieve.c'] = sieve[:idx]+'\n    fprintf(stderr,"P %u\\n", iend+1);\n'+sieve[idx:]
        built = compile_objects(a.stock,a.out/mode,sources)
        lib = a.out/f'libtifa-{mode}.a'
        shutil.copyfile(archive,lib)
        subprocess.run(['ar','r',lib,*built,obj],check=True,env=dict(os.environ,ZERO_AR_DATE='1'))
        subprocess.run(['ranlib',lib],check=True)
        assert all(member(lib,p.name)==p.read_bytes() for p in [*built,obj])
        for hint in ('default','balanced'):
            link(a.stock,a.out/f'{mode}-{hint}',a.drivers/f'driver-{hint}.c',[],*libs,archive=lib)
    for hint in ('default','balanced'):
        for mode,lib in [('combined',archive),('stock',original)]:
            link(a.stock,a.out/f'{mode}-{hint}',a.drivers/f'driver-{hint}.c',[],*libs,archive=lib)
    link_public_cli(a.stock,a.gmp,a.out/'libtifa-candidate.a',a.out/'tifa-moment')

if __name__=='__main__':
    main()
