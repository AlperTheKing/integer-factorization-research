"""Change only the retained TIFA general policy's relative ECM budget."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from hybrid_shape_build import HERE, ROOT_PRODUCT, digest, replace
sys.path.insert(0,str(HERE.parent/'tifa104'))
from build_variant import compile_objects

ARMS=('stock','combined','budget30','budget45','budget67','unbalanced','curve')
BUDGETS={name:format(0.2*5**(i/4),'.15g')
         for i,name in enumerate(('combined','budget30','budget45','budget67','unbalanced'))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('shape','release','archive','gmp','mpfr','flint','out'):
        p.add_argument(arg,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    assert digest(a.archive)==ROOT_PRODUCT
    a.out.mkdir()
    for name in ('stock','combined','curve','unbalanced'):
        shutil.copyfile(a.shape/(name+'.dylib'),a.out/(name+'.dylib'))
    common=['clang','-O3','-DNDEBUG','-std=c11','-fno-vectorize','-fno-slp-vectorize']
    lib=a.release/'tifa_factor-0.5.2/lib'
    source=lib/'algo/src/tifa_factor.c'
    member=['ar','p',a.archive,'tifa_factor.c.o']
    stock=['ar','p',a.release/'build/lib/libtifa.a','tifa_factor.c.o']
    assert subprocess.check_output(member)==subprocess.check_output(stock)
    for name in ('budget30','budget45','budget67'):
        text=replace(source.read_text(),'#define TFACTOR_ECM_BUDGET 0.2',
                     '#define TFACTOR_ECM_BUDGET '+BUDGETS[name])
        work=a.out/name
        obj,=compile_objects(a.release,work,{'tifa_factor.c':text})
        patched=work/'libtifa.a'
        shutil.copyfile(a.archive,patched)
        subprocess.run(['ar','r',patched,obj],check=True,env=dict(os.environ,ZERO_AR_DATE='1'))
        assert subprocess.check_output(['ar','p',patched,'tifa_factor.c.o'])==obj.read_bytes()
        inc=[a.gmp/'include',a.release/'build',lib/'algo/include',lib/'data/include',lib/'utils/include']
        subprocess.run([*common,'-dynamiclib','-Wl,-exported_symbol,_range_factor','-DTIFA',
                        *['-I'+str(d) for d in inc],HERE/'hybrid_range_adapter.c',patched,
                        '-L'+str(a.gmp/'lib'),'-lgmp','-lpthread','-lm','-o',a.out/(name+'.dylib')],check=True)
    old=(a.shape/'service.c').read_text()
    new_names='{'+','.join('"'+s+'"' for s in ARMS)+'}'
    old_names='{"stock","combined","mainline","curve","unbalanced","flint","pari"}'
    driver=a.out/'service.c'
    driver.write_text(replace(old,old_names,new_names))
    subprocess.run([*common,*['-I'+str(d/'include') for d in (a.gmp,a.flint,a.mpfr)],
                    driver,a.shape/'libroute.a','-L'+str(a.flint/'lib'),'-lflint',
                    '-L'+str(a.gmp/'lib'),'-lgmp','-lpthread','-ldl','-o',a.out/'runner'],check=True)
    (a.out/'empty').mkdir()
    (a.out/'direct.cfg').write_text('0 0\n')
    binaries={m:digest(a.out/(m+'.dylib')) for m in ARMS}
    (a.out/'build.json').write_text(json.dumps(dict(arms=ARMS,budgets=BUDGETS,binaries=binaries,
        runner=digest(a.out/'runner'),fixed_source=digest(source),archive=ROOT_PRODUCT,
        adapter=digest(HERE/'hybrid_range_adapter.c'),driver=digest(driver),build=digest(Path(__file__))),indent=2)+'\n')


if __name__=='__main__':
    main()
