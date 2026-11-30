"""Build a scalar true-base moment selector over the ordinary KS winner and runner-up."""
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


def tables(path):
    primes = []
    for p in range(2, 10000):
        if all(p % q for q in primes if q*q <= p):
            primes.append(p)
        if len(primes) == 1024:
            break
    ks = [k for k in range(1, 98, 2) if all(k % (j*j) for j in (3, 5, 7))]
    a = 2**0.25
    two = [(1+a**3/(2-a))/2, (1+a)/2, (1+a*a)/2, (1+a)/2]
    with path.open('x') as f:
        def array(name, body, items):
            print(f'static {name}: [{body}; {len(items)}] = [', file=f)
            for row in items:
                print(f'{row},', file=f)
            print('];', file=f)
        array('PENALTY', 'f64', [-math.log(k)/8 for k in range(1,98,2)])
        array('TWO', 'f64', [math.log(x) for x in two])
        odd, tail, bits = [], [], bytearray()
        for idx,p in enumerate(primes[1:], 1):
            pos = sum(1 << (k//2) for k in ks if pow(k,(p-1)//2,p)==1)
            zero = sum(1 << (k//2) for k in ks if not k % p)
            a = p**0.25
            odd.append((p, pos, zero, math.log1p(2*(a-1)/(p-a)), math.log1p((a-1)/p)))
            if idx >= 300:
                tail.append(((1<<64)//p, (1<<32)%p, (1<<64)%p, (1<<96)%p, len(bits)))
                start = len(bits)
                bits.extend(bytes(p))
                for r in range(1,(p+1)//2):
                    bits[start+r*r%p] = 1
        words = [sum(v << i for i,v in enumerate(bits[start:start+64])) for start in range(0,len(bits),64)]
        array('ODD', '(u32,u64,u64,f64,f64)', odd)
        array('TAIL', '(u64,u32,u32,u32,u32)', tail)
        array('QR', 'u64', words)


def source(original, observer):
    decl = 'extern uint32_t tifa_moment_pair(uint64_t,uint64_t,uint32_t,uint32_t,const int8_t*,uint32_t,uint32_t,double*);\n'
    original = one(original,'uint32_t ks_multiplier(const mpz_t n,',decl+'uint32_t ks_multiplier(const mpz_t n,')
    anchor = '    //\n    // k is squarefree:'
    trace = """        gmp_fprintf(stderr,"PAIR %Zx %u %u %u %u %u %u %.17g %.17g\\n",
                    n,size_base,ncand,ks_mults[leader],ks_mults[runner],mult,status,values[0],values[1]);
""" if observer else ''
    added = """#if GMP_NUMB_BITS == 64
    if (any_residue && mpz_sizeinbase(n,2) >= 100 && mpz_sizeinbase(n,2) <= 104 && ncand >= 2) {
        const uint32_t leader = imult;
        uint32_t runner = UINT32_MAX;
        double next_score = 0;
        for (uint32_t c=0; c<ncand; ++c) {
            if (cand[c]!=leader && (runner==UINT32_MAX || score[c]>next_score)) {
                runner=cand[c];
                next_score=score[c];
            }
        }
        double values[2] = {0,0};
        const uint32_t status = tifa_moment_pair(mpz_getlimbn(n,0),mpz_getlimbn(n,1),
            size_base,nprimes,legendre_n,ks_mults[leader],ks_mults[runner],values);
        if (status==2) {
            imult=runner;
            mult=ks_mults[imult];
        }
""" + trace + """    }
#endif
"""
    return ('#include <stdio.h>\n' if observer else '')+one(original,anchor,added+anchor)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('stock','combined','drivers','gmp','flint','mpfr','out'):
        p.add_argument(name,type=lambda x:Path(x).resolve())
    a = p.parse_args()
    a.out.mkdir()
    tables(a.out/'pair_tables.rs')
    obj = a.out/'moment_pair.o'
    subprocess.run([*RUST,'--crate-type=lib','--emit=obj','-C','panic=abort',HERE/'moment_pair.rs','-o',obj],
                   env=dict(os.environ,PAIR_TABLE_DIR=str(a.out)),check=True)
    native = a.stock/'build/lib/libtifa.a'
    combined = a.combined/'libtifa-root-product.a'
    def member(lib, name):
        return subprocess.check_output(['ar','p',lib,name])
    assert member(native,'funcs.c.o')==member(combined,'funcs.c.o')
    libs = a.flint,a.gmp,a.mpfr
    def service(label, mode, lib):
        link(a.stock,a.out/f'{label}-{mode}',a.drivers/f'driver-{mode}.c',[],*libs,archive=lib)
    for label,lib in [('stock',native),('combined',combined)]:
        for mode in ('default','balanced'):
            service(label,mode,lib)
    text = (source_root(a.stock)/'lib/utils/src/funcs.c').read_text()
    for label in ('pair','observer'):
        objects = [*compile_objects(a.stock,a.out/label,{'funcs.c':source(text,label=='observer')}),obj]
        lib = a.out/f'libtifa-{label}.a'
        shutil.copyfile(combined,lib)
        subprocess.run(['ar','r',lib,*objects],env=dict(os.environ,ZERO_AR_DATE='1'),check=True)
        subprocess.run(['ranlib',lib],check=True)
        assert all(member(lib,o.name)==o.read_bytes() for o in objects)
        for mode in ('default','balanced') if label=='pair' else ('balanced',):
            service(label,mode,lib)
        if label=='pair':
            link_public_cli(a.stock,a.gmp,lib,a.out/'tifa-fast')


if __name__=='__main__':
    main()
