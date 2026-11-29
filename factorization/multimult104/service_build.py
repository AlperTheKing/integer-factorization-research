"""Build the ranked private scalar kernel plus complete multi-multiplier service."""
import argparse
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


base=load('baseline_service_builder',HERE.parent/'allrelations104/service_build.py')
rank=load('ranked_service_builder',HERE/'trace_build.py')


def instrument(source,v):
    fun='mpqs' if v==1 else 'mpqs3'
    rep=base.fused.replace_once
    src=base.fused.instrument(rank.ranked(base.scores.instrument(source,v),v),v)
    src=rep(src,'#include "fused_bench_hook.h"','#include "service.h"')
    src=rep(src,'  ++fb_attempts;', '  unsigned mm_done=0;')
    src=rep(src,f'    if (!{fun}_next_pol(qs))',
                f'    if (mm_limit && mm_done>=mm_limit) return -71;\n    if (!{fun}_next_pol(qs))')
    src=rep(src,'    ++fb_polys;','''    if (mm_limit) ++mm_done;
#ifdef MM_AUDIT
    ++mm_stats.polys[mm_rank-1];
#endif''')
    for retry in (1,2 if v==1 else 3):
        n=f'if (err==-4) err={fun}_factor0(qs, N,max_bits,factors,{retry});'
        src=rep(src,n,n.replace('err==-4','!mm_limit && err==-4'))
    return src


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for label in ('src','out','refs','gmp','flint','mpfr'): ap.add_argument(label,type=Path)
    ap.add_argument('--audit',action='store_true')
    a=ap.parse_args()
    src,out,refs=(p.resolve() for p in (a.src,a.out,a.refs))
    if src==out or src in out.parents: raise ValueError("build outside upstream")
    git=['git','-C',str(src)]
    assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==base.fused.PIN
    subprocess.run([*git,'diff','--quiet',base.fused.PIN],check=True)
    out.mkdir(parents=True,exist_ok=True)
    (out/'moment_weights.h').write_text(base.scores.header())
    up=src/'factor/kmpqs'
    cc=[os.getenv('CC','cc'),'-std=gnu11','-O3','-DNDEBUG','-DKMPQS_NO_SIMD']
    if a.audit: cc.append('-DMM_AUDIT')
    cc+=['-I'+str(p) for p in (HERE,out,up,src/'arith/limb',src/'include',src/'ytools',
                                a.gmp/'include',a.flint/'include',a.mpfr/'include')]
    obs=[]
    for v in (1,3):
        name=f'kmpqs{v}';path=out/(name+'.c')
        path.write_text(instrument((up/path.name).read_text(),v))
        obj=out/(name+'.o')
        rename=['-D'+name+'_'+s+'=sr_'+name+'_'+s for s in ('run','ctx_new','ctx_free','row','param')]
        subprocess.run(cc+rename+['-c',str(path),'-o',str(obj)],check=True)
        obs.append(str(obj))
    subprocess.run(cc+[str(HERE/'service_bench.c'),str(HERE/'service.c'),str(HERE.parent/'cfrac104/fused.c'),*obs,
                       str(refs/'kmpqs1.o'),str(refs/'kmpqs3.o'),str(refs/'stock/libasal_kmpqs.a'),
                       '-L'+str(a.gmp/'lib'),'-L'+str(a.flint/'lib'),'-lflint','-lgmp','-lm','-o',str(out/'bench')],check=True)


if __name__=='__main__':main()
