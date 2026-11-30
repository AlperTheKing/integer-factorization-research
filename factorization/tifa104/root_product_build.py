"""Build the exact factor-base root on the expanded scalar 0.5.2 archive, optionally with power8."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
from build_variant import compile_objects, link, source_root
from fill_build import RUST
from tail_build import one, tail_source

HERE=Path(__file__).resolve().parent


def link_public_cli(stock,gmp,archive,output):
    src=source_root(stock)/'lib'
    includes=[stock/'build',src/'algo/include',src/'data/include',src/'utils/include',gmp/'include']
    subprocess.run(['clang','-O2','-std=c11','-fno-vectorize','-fno-slp-vectorize',
                    *['-I'+str(p) for p in includes],HERE/'fast_cli.c',archive,
                    '-L'+str(gmp/'lib'),'-lgmp','-pthread','-lm','-o',output],check=True)


def root_only(s, expected_reads):
    s=one(s, '#include "siqs_sieve.h"', '#include "siqs_sieve.h"\n'
          'extern void tifa_init_factor_base_product(mpz_ptr, const uint32_t *, size_t);')
    s=one(s,'Product tree of primes in factor base.','Product of every prime in the factor base.')
    s=one(s,'    mpz_tree_t *ptree;','    mpz_t base_product;')
    s=one(s,'    context->ptree = prod_tree_ui(context->factor_base);',
          '    tifa_init_factor_base_product(context->base_product, context->factor_base->data,\n'
          '                                  context->factor_base->length);')
    s=one(s,'        free_mpz_tree(context->ptree);','        mpz_clear(context->base_product);')
    term='context->ptree->data[0]'
    if s.count(term)!=expected_reads:raise ValueError('factor-base consumers changed')
    s=s.replace(term,'context->base_product')
    if 'ptree' in s:raise ValueError('an unhandled product-tree consumer remains')
    return s


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('stock','expanded','driver','gmp','flint','mpfr','out'):
        p.add_argument(name,type=Path)
    p.add_argument('--power8',type=Path,help='add the root change to this measured power8 package')
    p.add_argument('--qa',action='store_true')
    a=p.parse_args()
    src=source_root(a.stock)
    base=tail_source((src/'lib/algo/src/siqs.c').read_text())
    if src.name!='tifa_factor-0.5.2' or (a.expanded/'siqs.c').read_text()!=base:
        raise ValueError('expected the expanded SIQS source from 0.5.2')
    if a.power8:
        from smooth_power_build import patched_siqs
        package=a.power8
        base=patched_siqs(base)
        archive=package/'libtifa-smooth-power.a'
    else:
        package=a.expanded
        archive=package/'libtifa-fast.a'
    if ((package/'siqs.c').read_text()!=base or
        subprocess.check_output(['ar','p',archive,'siqs.c.o'])!=(package/'siqs.c.o').read_bytes()):
        raise ValueError('supplied source and archive member do not match the selected package')
    a.out.mkdir()
    siqs,=compile_objects(a.stock,a.out,{'siqs.c':root_only(base,3 if a.power8 else 2)})
    rust=a.out/'root_product_pack.o'
    subprocess.run([*RUST,'-C','panic=abort','--crate-type=lib','--emit=obj',HERE/'root_product.rs','-o',rust],check=True)
    adapter=a.out/'root_product.o'
    cc=['clang','-O3','-std=c11','-fno-vectorize','-fno-slp-vectorize','-I'+str(a.gmp/'include')]
    subprocess.run([*cc,'-c',HERE/'root_product.c','-o',adapter],check=True)
    dest=a.out/'libtifa-root-product.a'
    shutil.copyfile(archive,dest)
    objects=(siqs,rust,adapter)
    subprocess.run(['ar','r',dest,*objects],env=dict(os.environ,ZERO_AR_DATE='1'),check=True)
    subprocess.run(['ranlib',dest],check=True)
    for obj in objects:
        if subprocess.check_output(['ar','p',dest,obj.name])!=obj.read_bytes():raise ValueError('bad archive member')
    link(a.stock,a.out/'service',a.driver,[],a.flint,a.gmp,a.mpfr,archive=dest)
    link_public_cli(a.stock,a.gmp,dest,a.out/'tifa-fast')
    if a.qa:
        link(a.stock,a.out/'oracle',HERE/'root_product_test.c',[],a.flint,a.gmp,a.mpfr,archive=dest)
        subprocess.run([a.out/'oracle'],check=True)
        allocation=a.out/'allocation-check'
        link(a.stock,allocation,HERE/'root_product_alloc.c',[],a.flint,a.gmp,a.mpfr,archive=dest)
        with (a.out/'root_product-allocation.tsv').open('wb') as output:
            subprocess.run([allocation],stdout=output,check=True)
        subprocess.run([*RUST,'--test',HERE/'root_product.rs','-o',a.out/'pack-test'],check=True)
        subprocess.run([a.out/'pack-test','--test-threads=1'],check=True)


if __name__=='__main__':
    main()
