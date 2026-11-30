"""Extend the common arbitrary-size complete-output service for shape-blind testing."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
ARMS = ('stock','combined','mainline','curve','unbalanced','flint','pari')
ROOT_PRODUCT = 'b8a4d5f525b2ed5aaaaf38cc2f5a2f0349f34558d52c78e84048cf53d1e58d1c'
CURVE = '8b513dcdbeb8db599e3779a6df5285defaad345d3913ddd6920616899c007e9a'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old,new)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('wide','release','archive','curve','flint','pari','gmp','mpfr','out'):
        p.add_argument(key,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    assert digest(a.archive)==ROOT_PRODUCT and digest(a.curve)==CURVE
    a.out.mkdir()
    for name in ARMS[:3]:
        shutil.copyfile(a.wide/(name+'.dylib'),a.out/(name+'.dylib'))
    common=['clang','-O3','-DNDEBUG','-std=c11','-fno-vectorize','-fno-slp-vectorize',
            *['-I'+str(d/'include') for d in (a.gmp,a.flint,a.mpfr)],
            '-L'+str(a.gmp/'lib'),'-L'+str(a.flint/'lib')]
    so=['-dynamiclib','-Wl,-exported_symbol,_range_factor']
    lib=a.release/'tifa_factor-0.5.2/lib'
    for name in ('curve','unbalanced'):
        body=(HERE/'hybrid_range_adapter.c').read_text()
        if name=='unbalanced':
            body=replace(body, 'TIFA_FACTOR_RANDOM', 'TIFA_FACTOR_UNBALANCED')
        else:
            pos='    mpz_array_t *f ='
            body=replace(body,pos,'''    extern uint64_t yama_divisor(uint32_t, uint64_t, uint64_t);
    if (mpz_sizeinbase(n,2)>128) abort();
    uint64_t d=yama_divisor(1,mpz_getlimbn(n,1),mpz_getlimbn(n,0));
    if (d>1 && mpz_cmp_ui(n,d)>0 && mpz_divisible_ui_p(n,d)) {
        mpz_set_ui(p,d);
        mpz_divexact_ui(q,n,d);
        return 2;
    }
''' + pos)
        path=a.out/(name+'.c')
        path.write_text('#include <stdlib.h>\n'+body)
        includes=[a.release/'build',lib/'algo/include',lib/'data/include',lib/'utils/include']
        extra=[a.curve] if name=='curve' else []
        subprocess.run([*common,*so,'-DTIFA',*['-I'+str(d) for d in includes],path,a.archive,
                        *extra,'-lgmp','-lpthread','-lm','-o',a.out/(name+'.dylib')],check=True)
    adapter=HERE/'hybrid_shape_adapter.c'
    subprocess.run([*common,*so,'-DFLINT_ENGINE',adapter,'-lflint','-lgmp','-o',a.out/'flint.dylib'],check=True)
    subprocess.run([*common,*so,'-Wl,-exported_symbol,_shape_init','-DPARI_ENGINE',
                    '-I'+str(a.pari/'include'),adapter,a.pari/'lib/libpari.a','-lgmp','-lm','-o',a.out/'pari.dylib'],check=True)
    body=(HERE/'hybrid_range_service.c').read_text()
    body=replace(body,'{"stock","combined","mainline","embedded"}','{'+','.join('"'+s+'"' for s in ARMS)+'}')
    for old,new in [('fixed=4','fixed=7'),('engine>=4','engine>=7'),('int load[4]','int load[7]'),
                    ('fixed>=4','fixed>=7'),('factor_fn solve[4]','factor_fn solve[7]')]:
        body=replace(body,old,new)
    assert body.count('i<4;')==2
    body=body.replace('i<4;','i<7;')
    body=replace(body,'if(!solve[i]) return 2;','''if(!solve[i]) return 2;
        void (*prepare)(void)=(void (*)(void))dlsym(lib,"shape_init");
        if(prepare) prepare();''')
    body=replace(body,'int fallback=(!solve[arm](n,p,q) || !valid(n,p,q));',
                 'int raw=solve[arm](n,p,q);\n        int fallback=(!raw || !valid(n,p,q));')
    body=replace(body,'PRIu64 "\\n",n,names[arm],p,q,fallback,ns);',
                 'PRIu64 "\\t%d\\n",n,names[arm],p,q,fallback,ns,raw==2);')
    runner=a.out/'service.c'
    runner.write_text(body)
    router = a.out/'libroute.a'
    subprocess.run(['rustc','--edition=2021','--crate-type=staticlib','-C','opt-level=3',
                    '-C','panic=abort','-C','target-cpu=generic','-C','no-vectorize-loops',
                    '-C','no-vectorize-slp',HERE/'hybrid_range.rs','-o',router],check=True)
    subprocess.run([*common,runner,router,'-lflint','-lgmp','-lpthread','-ldl','-o',a.out/'runner'],check=True)
    (a.out/'empty').mkdir()
    (a.out/'direct.cfg').write_text('0 0\n')
    binary={name:digest(a.out/(name+'.dylib')) for name in ARMS}
    binary['runner']=digest(a.out/'runner')
    (a.out/'build.json').write_text(json.dumps(dict(binaries=binary,curve_archive=CURVE,
        combined_archive=ROOT_PRODUCT,build=digest(Path(__file__)),adapter=digest(adapter),
        common_driver=digest(HERE/'hybrid_range_service.c'),common_adapter=digest(HERE/'hybrid_range_adapter.c'),
        common_router=digest(HERE/'hybrid_range.rs')),indent=2)+'\n')


if __name__=='__main__':
    main()
