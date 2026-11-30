"""Build stock TIFA 0.5.2 and six matched single-input services."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
OLD = '76da6e9cab306516ddc18ca35b97ff0d48a654ebbb2070b1b5206dd3c22112ce'
NEW = '602fc976c0fbb284da3b9274be6487c964e9f769bd5d107864b7e32830d16bca'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('sdist','stock051','expanded051','gmp','flint','mpfr','out'):
        ap.add_argument(name,type=Path)
    a=ap.parse_args()
    a.out.mkdir()
    stock052=a.out/'stock052'
    original=HERE.parent/'hasse104'
    driver=(original/'tifa_driver.c').read_text()
    script=(original/'tifa_build.sh').read_text()
    assert script.count(OLD)==1 and script.count('0.5.1')==2
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/'build.sh').write_text(script.replace(OLD,NEW).replace('0.5.1','0.5.2'))
        (root/'tifa_driver.c').write_text(driver)
        subprocess.run(['sh',root/'build.sh',a.sdist,stock052,a.gmp,a.flint,a.mpfr],check=True)
    archives=[('stock051',a.stock051,'0.5.1',a.stock051/'build/lib/libtifa.a'),
              ('stock052',stock052,'0.5.2',stock052/'build/lib/libtifa.a'),
              ('expanded051',a.stock051,'0.5.1',a.expanded051)]
    for before,after in [('hex[28]','hex[33]'),('%27s','%32s'),('bits > 104','bits > 128')]:
        assert driver.count(before)==1
        driver=driver.replace(before,after)
    for hint in ('default','balanced'):
        source=a.out/f'driver-{hint}.c'
        assert driver.count('TIFA_FACTOR_RANDOM')==1
        source.write_text(driver if hint=='default' else driver.replace('TIFA_FACTOR_RANDOM','TIFA_FACTOR_BALANCED'))
        for engine,stock,version,archive in archives:
            lib=stock/f'tifa_factor-{version}'/'lib'
            include=[stock/'build',lib/'algo/include',lib/'utils/include',lib/'data/include',
                     a.flint/'include',a.gmp/'include',a.mpfr/'include']
            subprocess.run([os.getenv('CLANG','clang'),'-O3','-DNDEBUG','-std=c11',
                '-fno-vectorize','-fno-slp-vectorize',*['-I'+str(d) for d in include],
                source,archive,'-L'+str(a.flint/'lib'),'-lflint','-L'+str(a.gmp/'lib'),
                '-lgmp','-pthread','-lm','-o',a.out/f'{engine}-{hint}'],check=True)


if __name__=='__main__':
    main()
