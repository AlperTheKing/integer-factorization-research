"""Build signed numerator packing on the combined 0.5.2 archive with and without wide Y."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

from build_variant import compile_objects,link,source_root
from fill_build import RUST
from packed_extract_build import patch_source as patch_y, SOURCE
from root_product_build import link_public_cli
from tail_build import one
from bench import sha

HERE=Path(__file__).resolve().parent


def patch_x(source,bridge):
    where='static void mpz_set_mont2(mpz_t z, const uint64_t v[2])'
    source=one(source,where,bridge+'\n'+where)
    start='''        for (uint32_t irel = 0;
             irel < dependencies->data[idep]->length;
             irel++) {'''
    # The older general extraction function also has a differently placed loop.
    prefix,body=source.split('ecode_t find_factors_decomp(',1)
    body=one(body,start,'''#if USE_PACKED_X
        if (mont) kx=packed_x(xm,xi_array->data,dependencies->data[idep]->data,
                              dependencies->data[idep]->length,n,&mod,gcd);
#endif
'''+start)
    old='''            if (mont) {
                uint64_t u[2];
                mont2_residue(u, xi_array->data[irow], n, &mod, gcd);
                mont2_mul(xm, xm, u, &mod);
                kx++;
            } else'''
    body=one(body,old,'#if USE_PACKED_X\n            if (!mont)\n#else\n'+old+'\n#endif')
    return prefix+'ecode_t find_factors_decomp('+body


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ('stock','combined','wide_y','drivers','flint','gmp','mpfr','out'):
        cli.add_argument(k,type=lambda s:Path(s).resolve())
    cli.add_argument('--qa',action='store_true')
    a=cli.parse_args()
    a.out.mkdir()
    original=source_root(a.stock)/'lib/utils/src/lindep.c'
    assert sha(original)==SOURCE
    combined=a.combined/'libtifa-root-product.a'
    wide=a.wide_y/'libtifa-packed128.a'
    raw=original.read_text()
    wide_source=patch_y(raw)
    assert wide_source==(a.wide_y/'packed128/lindep.c').read_text()
    member=lambda ar,k: subprocess.check_output(['ar','p',ar,k])
    assert member(combined,'lindep.c.o')==member(a.stock/'build/lib/libtifa.a','lindep.c.o')
    assert member(wide,'lindep.c.o')==(a.wide_y/'packed128/lindep.c.o').read_bytes()
    assert member(wide,'packed_extract.o')==(a.wide_y/'packed_extract.o').read_bytes()
    member_names=lambda ar:set(subprocess.check_output(['ar','t',ar],text=True).splitlines())
    assert member_names(wide)==member_names(combined)|{'packed_extract.o'}
    assert all(member(wide,k)==member(combined,k) for k in member_names(combined)-{'lindep.c.o'} if not k.startswith('__.SYMDEF'))
    bridge=(HERE/'packed_numerator_bridge.c').read_text()
    probe=a.out/'abi-probe.c'
    probe.write_text('#include <stdint.h>\n#include <limits.h>\n#include <gmp.h>\n#define PACKED_X_ABI_PROBE 1\n'
                     +bridge+'\n#if !USE_PACKED_X\n#error layout unavailable\n#endif\n')
    test=subprocess.run(['clang','-std=c11','-DPACKED_X_ABI=1','-I'+str(a.gmp/'include'),
                         '-fsyntax-only',probe],capture_output=True)
    supported=test.returncode==0
    if not supported:
        print('GMP ABI does not qualify; using the ordinary numerator path.')
    rust=a.out/'packed_numerator.o'
    if supported:
        subprocess.run([*RUST,'-C','panic=abort','--crate-type=lib','--emit=obj',
                        HERE/'packed_numerator.rs','-o',rust],check=True)
    if a.qa and supported:
        subprocess.run([*RUST,'--test',HERE/'packed_numerator.rs','-o',a.out/'rust-test'],check=True)
        subprocess.run([a.out/'rust-test','--test-threads=1'],check=True)
    env=dict(os.environ,ZERO_AR_DATE='1')
    deps=(a.flint,a.gmp,a.mpfr)
    for name,archive,source in [('base',combined,raw),('y',wide,wide_source),('x',combined,raw),('xy',wide,wide_source)]:
        if name in ('x','xy'):
            patched=patch_x(source,bridge)
            flags=[f'-DPACKED_X_ABI={int(supported)}','-DPACKED_PAIR_WORDS=1']
            obj,=compile_objects(a.stock,a.out/name,{'lindep.c':patched},flags)
            dest=a.out/f'libtifa-{name}.a'
            shutil.copyfile(archive,dest)
            parts=[obj,rust] if supported else [obj]
            subprocess.run(['ar','r',dest,*parts],check=True,env=env)
            subprocess.run(['ranlib',dest],check=True,env=env)
            assert all(member(dest,p.name)==p.read_bytes() for p in parts)
            archive=dest
            if a.qa and supported:
                anchor='            mpz_set_mont2(x, xm);'
                check='''static void verify_x(mpz_srcptr,mpz_srcptr,const mpz_t*,const uint32_t*,uint32_t,uint32_t,int);'''
                diagnostic=one(patched,'ecode_t find_factors_decomp(',check+'\necode_t find_factors_decomp(')
                diagnostic=one(diagnostic,anchor,anchor+'''
            verify_x(n,x,xi_array->data,dependencies->data[idep]->data,
                     dependencies->data[idep]->length,kx,1);''')+'\n'+(HERE/'packed_numerator_test.c').read_text()
                obj,=compile_objects(a.stock,a.out/f'qa-{name}',{'lindep.c':diagnostic},flags)
                runner=a.out/'test.c'
                runner.write_text('int test_x(void); int main(void){return test_x();}\n')
                link(a.stock,a.out/f'test-{name}',runner,[obj],*deps,archive=archive)
                subprocess.run([a.out/f'test-{name}'],check=True)
                for hint in ['default','balanced']:
                    link(a.stock,a.out/f'check-{name}-{hint}',a.drivers/f'driver-{hint}.c',[obj],*deps,archive=archive)
            link_public_cli(a.stock,a.gmp,archive,a.out/f'tifa-{name}')
        for hint in ['default','balanced']:
            link(a.stock,a.out/f'{name}-{hint}',a.drivers/f'driver-{hint}.c',[],*deps,archive=archive)


if __name__=='__main__':
    main()
