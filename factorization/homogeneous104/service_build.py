"""Build the native homogeneous-slope and equal-position integer controls."""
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



def instrument(source,v):
    fun='mpqs' if v==1 else 'mpqs3'
    field='' if v==1 else '_64'
    rep=base.fused.replace_once
    text=base.fused.instrument(base.scores.instrument(source,v),v)
    text=rep(text,'#include "fused_bench_hook.h"','#include "service.h"')
    text=rep(text,'fb_start(N,qs->multiplier,primes,used)',
             'hm_begin(N,qs->multiplier,primes,used,qs->logbound/(log(qs->maxval_dbl)-qs->accept*log(2.0)),qs->accept)')
    text=rep(text,'  ++fb_attempts;', '')
    return rep(text,'    ++fb_polys;',f"""
    if (fb_enabled && hm_den>1 && hm_pending()) {{
        uint16_t roots[2*{fun.upper()}_MAX_ADIV_ALL];
        for (unsigned j=0;j<qs->nAdiv_total;++j) {{
            roots[2*j]=qs->Adiv_start1[j];
            roots[2*j+1]=qs->Adiv_active[j] ? roots[2*j] : qs->Adiv_start2[j];
        }}
        if (hm_side(qs->A{field},(int64_t)qs->B{field},qs->sievelen,qs->disp,
                    qs->FB_start,qs->FBk_start,roots,qs->Adiv_active,
                    qs->nFBk,qs->nFB,qs->nAdiv_total)) goto fused_done;
    }}
#ifdef HM_AUDIT
    ++hm_stats.native_polys;
#endif""")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for label in ('src','out','refs','gmp','flint','mpfr'): ap.add_argument(label,type=Path)
    ap.add_argument('--audit',action='store_true')
    ap.add_argument('--dense',action='store_true',help='audit the same scores and rows without odd-u compression')
    a=ap.parse_args()
    if a.dense and not a.audit: ap.error('--dense is an audit control')
    src,out,refs=(p.resolve() for p in (a.src,a.out,a.refs))
    if src==out or src in out.parents: raise ValueError("build outside upstream")
    git=['git','-C',str(src)]
    assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==base.fused.PIN
    subprocess.run([*git,'diff','--quiet',base.fused.PIN],check=True)
    out.mkdir(parents=True,exist_ok=True)
    (out/'moment_weights.h').write_text(base.scores.header())
    up=src/'factor/kmpqs'
    cc=[os.getenv('CC','cc'),'-std=gnu11','-O3','-DNDEBUG','-DKMPQS_NO_SIMD']
    if a.audit: cc.append('-DHM_AUDIT')
    if a.dense: cc.append('-DHM_DENSE')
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
