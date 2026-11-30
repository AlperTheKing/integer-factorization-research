"""Package relative Montgomery scale restoration in TIFA's native extraction."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from build_variant import compile_objects, link, source_root

HERE=Path(__file__).resolve().parent
SOURCE='b8c95761a59866be64a516c43c4998801b4df2c56d6513cf1b08401aa01128e4'
CALLS='''            mont2_unscale(xm, kx, &mod);
            mont2_unscale(ym, ky, &mod);'''
MARKER='static inline void mont2_residue('
ALIGN='''/* Retain the common unit R^-min(kx,ky), which leaves gcds unchanged. */
static inline void mont2_align_scales(uint64_t x[2], uint32_t kx,
                                      uint64_t y[2], uint32_t ky,
                                      const mont2_t* m) {
    if (kx > ky) {
        mont2_unscale(x, kx - ky, m);
    } else if (ky > kx) {
        mont2_unscale(y, ky - kx, m);
    }
}

'''


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('stock','combined','driver_dir','gmp','flint','mpfr','out'):
        ap.add_argument(arg,type=Path)
    ap.add_argument('--qa',action='store_true')
    a=ap.parse_args()
    out=a.out.resolve()
    out.mkdir()
    src=source_root(a.stock)/'lib/utils/src/lindep.c'
    raw=src.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE:
        raise ValueError('unexpected lindep.c')
    archive=a.combined/'libtifa-root-product.a'
    native=a.stock/'build/lib/libtifa.a'
    member=lambda arc:subprocess.check_output(['ar','p',arc,'lindep.c.o'])
    if member(archive)!=member(native):
        raise ValueError('the baseline extractor differs from native 0.5.2')
    original=raw.decode()
    assert original.count(CALLS)==original.count(MARKER)==1
    modified=original.replace(MARKER,ALIGN+MARKER).replace(CALLS,'            mont2_align_scales(xm, kx, ym, ky, &mod);')
    obj,=compile_objects(a.stock,out,{'lindep.c':modified})
    fast=out/'libtifa-shared-scale.a'
    shutil.copyfile(archive,fast)
    env=dict(os.environ,ZERO_AR_DATE='1')
    subprocess.run(['ar','r',fast,obj],check=True,env=env)
    subprocess.run(['ranlib',fast],check=True,env=env)
    if member(fast)!=obj.read_bytes():
        raise ValueError('unexpected packaged object')
    args=(a.flint,a.gmp,a.mpfr)
    for hint in ('default','balanced'):
        for engine,lib in [('stock',native),('combined',archive),('candidate',fast)]:
            link(a.stock,out/f'{engine}-{hint}',a.driver_dir/f'driver-{hint}.c',[],*args,archive=lib)
    link(a.stock,out/'tifa-fast',HERE/'fast_cli.c',[],*args,archive=fast)
    if a.qa:
        source=modified+'\n'+(HERE/'shared_scale_test.c').read_text()
        test_obj,=compile_objects(a.stock,out/'oracle',{'lindep.c':source})
        entry=out/'check.c'
        entry.write_text('int shared_scale_test(void);\nint main(void) { return shared_scale_test(); }\n')
        link(a.stock,out/'check',entry,[test_obj],*args,archive=fast)
        subprocess.run([out/'check'],check=True)


if __name__=='__main__':
    main()
