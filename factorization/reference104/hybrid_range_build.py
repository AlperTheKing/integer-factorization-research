"""Build four scalar adapters with isolated symbols and a measured Rust routing call."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'tifa104'))
from msiqs_build import PIN
import bench

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('release','combined','msiqs','flint','gmp','mpfr','out'):p.add_argument(arg,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    assert subprocess.check_output(['git','-C',a.msiqs,'rev-parse','HEAD'],text=True).strip()==PIN
    subprocess.run(['git','-C',a.msiqs,'diff','--quiet',PIN],check=True)
    a.out.mkdir()
    (a.out/'empty').mkdir()
    (a.out/'direct.cfg').write_text('0 0\n')
    src=a.release/'tifa_factor-0.5.2/lib'
    common=['clang','-O3','-DNDEBUG','-std=c11','-fno-vectorize','-fno-slp-vectorize','-I'+str(a.gmp/'include')]
    shared=['-dynamiclib','-Wl,-exported_symbol,_range_factor']
    libs=['-L'+str(a.gmp/'lib'),'-lgmp','-lm','-lpthread']
    commands=[]
    def run(args):
        commands.append(list(map(str,args)));subprocess.run(args,check=True)
    archives=[a.release/'build/lib/libtifa.a',a.combined]
    for name,archive in zip(('stock','combined'),archives,strict=True):
        run([*common,*shared,'-DTIFA',*['-I'+str(path) for path in (a.release/'build',src/'algo/include',src/'data/include',src/'utils/include')],HERE/'hybrid_range_adapter.c',archive,*libs,'-o',a.out/(name+'.dylib')])
    for name in ('mainline','embedded'):
        parent=a.msiqs if name=='mainline' else a.msiqs/'embedded'
        units=['siqs.c','lanczos.c','tinyecm64.c','pr32_iter.c']
        opt=['-DMAINLINE'] if name=='mainline' else []
        run([*common,*shared,'-falign-loops=32',*opt,'-I'+str(parent),HERE/'hybrid_range_adapter.c',*[parent/u for u in units],*libs,'-o',a.out/(name+'.dylib')])
    run(['rustc','--edition=2021','--crate-type=lib','--emit=obj','-C','opt-level=3','-C','panic=abort','-C','target-cpu=generic','-C','no-vectorize-loops','-C','no-vectorize-slp',HERE/'hybrid_range.rs','-o',a.out/'route.o'])
    run([*common,'-I'+str(a.flint/'include'),'-I'+str(a.mpfr/'include'),HERE/'hybrid_range_service.c',a.out/'route.o','-L'+str(a.flint/'lib'),'-lflint',*libs,'-o',a.out/'runner'])
    (a.out/'build.json').write_text(json.dumps(dict(msiqs=PIN,input_archives=[bench.sha(p) for p in archives],commands=commands),indent=2)+'\n')

if __name__=='__main__':main()
