"""Link one lazy selection policy and independently logged copies for verification."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from build_variant import compile_objects, link, source_root
from scan_build import RUST_FLAGS
from shared_scale_build import SOURCE

HERE=Path(__file__).resolve().parent
ENTRY='ecode_t find_factors_decomp('
LOOP='    for (uint32_t idep = 0; idep < dependencies->length; idep++) {'
GCD='        mpz_gcd(gcd, x, n);'
PROPER='(mpz_cmp_ui(gcd, 1) != 0 && mpz_cmp(gcd, n) != 0)'


def change(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)


def rewrite(src,candidate,logged):
    prefix,sep,body=src.partition(ENTRY)
    assert sep
    follow=GCD
    if candidate:
        prefix+=(HERE/'dependency_order.c').read_text()+'\n'
        body=change(body,LOOP,'''    uint32_t preferred = 1;
    for (uint32_t step = 0; step < dependencies->length; step++) {
        const uint32_t idep = step == 1 ? preferred : (step == preferred ? 1 : step);''')
        follow+='''\n        if (step == 0 && dependencies->length > 2 &&
            (mpz_cmp_ui(gcd,1) == 0 || mpz_cmp(gcd,n) == 0) &&
            mpz_fdiv_ui(n,4) == 1) {
            const size_t bits = mpz_sizeinbase(n,2);
            if (bits >= 72 && bits <= 104) {
                const uint32_t pick = jacobi_preferred(n,xi_array,yi_decomp,dependencies,factor_base);
                if (pick) preferred = pick;
                REPORT_PICK
            }
        }'''
        log='gmp_fprintf(stderr, "P %Zx %u %u\\n", n, dependencies->length, pick);'
        follow=follow.replace('REPORT_PICK',log if logged else '')
    if logged:
        step='step' if candidate else 'idep'
        follow+='\n        gmp_fprintf(stderr,"G %Zx %u %u %Zd\\n",n,'+step+',idep,gcd);'
    return prefix+sep+change(body,GCD,follow)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('stock','combined','driver_dir','gmp','flint','mpfr','out'):
        ap.add_argument(name,type=Path)
    a=ap.parse_args()
    out=a.out.resolve()
    out.mkdir()
    src=(source_root(a.stock)/'lib/utils/src/lindep.c').read_bytes()
    assert hashlib.sha256(src).hexdigest()==SOURCE
    native=a.stock/'build/lib/libtifa.a'
    base=a.combined/'libtifa-root-product.a'
    assert subprocess.check_output(['ar','p',base,'lindep.c.o'])==subprocess.check_output(['ar','p',native,'lindep.c.o'])
    rust=out/'dependency_order.o'
    rs=HERE/'dependency_order.rs'
    subprocess.run(['rustc',*RUST_FLAGS,'-C','panic=abort','--crate-type=lib','--emit=obj',rs,'-o',rust],check=True)
    subprocess.run(['rustc',*RUST_FLAGS,'--test',rs,'-o',out/'rust-check'],check=True)
    subprocess.run([out/'rust-check'],check=True)
    obj,=compile_objects(a.stock,out,{'lindep.c':rewrite(src.decode(),True,False)})
    fast=out/'libtifa-dependency-order.a'
    shutil.copyfile(base,fast)
    env=dict(os.environ,ZERO_AR_DATE='1')
    subprocess.run(['ar','r',fast,obj,rust],check=True,env=env)
    subprocess.run(['ranlib',fast],check=True,env=env)
    for member in (obj,rust):
        assert subprocess.check_output(['ar','p',fast,member.name])==member.read_bytes()
    args=(a.flint,a.gmp,a.mpfr)
    driver=a.driver_dir/'driver-default.c'
    for engine,lib in [('stock',native),('combined',base),('candidate',fast)]:
        link(a.stock,out/engine,driver,[],*args,archive=lib)
        if engine!='stock':
            logger,=compile_objects(a.stock,out/(engine+'-audit'),{'lindep.c':rewrite(src.decode(),engine=='candidate',True)})
            link(a.stock,out/(engine+'-logged'),driver,[logger],*args,archive=lib)
    link(a.stock,out/'tifa-fast',HERE/'fast_cli.c',[],*args,archive=fast)


if __name__=='__main__':
    main()
