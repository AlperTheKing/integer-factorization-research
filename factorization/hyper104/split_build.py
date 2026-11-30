"""Link the Rust and two incumbent C window searches with the same balanced TIFA finish."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('rust','stock','archive','flint','gmp','mpfr','out'):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    a.out.mkdir()
    sources=[a.rust,a.archive,Path(__file__),*[HERE/name for name in ('split_bench.c','bsgs.c','bsgs.h','stage.c','stage.h')]]
    def checksums():
        return {path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in sources}
    frozen=checksums()
    lib=a.out/'libsplit.a'
    subprocess.run(['rustc','--edition=2021','--crate-type=staticlib','-O','-C','panic=abort',
                    '-C','target-cpu=generic','-C','no-vectorize-loops','-C','no-vectorize-slp',
                    a.rust,'-o',lib],check=True)
    src=a.stock/'tifa_factor-0.5.1/lib'
    includes=[a.stock/'build',src/'algo/include',src/'utils/include',src/'data/include',
              *[d/'include' for d in (a.flint,a.gmp,a.mpfr)]]
    subprocess.run(['clang','-O3','-DNDEBUG','-std=c11','-fno-vectorize','-fno-slp-vectorize',
                    *['-I'+str(d) for d in includes],HERE/'split_bench.c',HERE/'bsgs.c',HERE/'stage.c',
                    lib,a.archive,'-L'+str(a.flint/'lib'),'-lflint','-L'+str(a.gmp/'lib'),'-lgmp',
                    '-lm','-pthread','-o',a.out/'service'],check=True)
    if frozen!=checksums(): raise ValueError('a source or archive changed during compilation')
    meta=dict(sources=frozen,binary=hashlib.sha256((a.out/'service').read_bytes()).hexdigest(),
              rustc=subprocess.check_output(['rustc','--version'],text=True).strip(),
              clang=subprocess.check_output(['clang','--version'],text=True).splitlines()[0])
    (a.out/'build.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    main()
