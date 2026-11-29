"""Build private copies of the native classical-scored scalar MPQS kernels."""
import argparse
import importlib.util
import os
import re
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fused = load("fused_builder", HERE.parent / "cfrac104/fused_bench_build.py")
scores = load("classic_builder", HERE.parent / "lp104/multiplier_build.py")


def instrument(source, v):
    text = fused.instrument(scores.instrument(source,v),v)
    text = fused.replace_once(text, '#include "fused_bench_hook.h"', '#include "service.h"')
    text = fused.replace_once(text, 'fb_start(N,qs->multiplier,primes,used)',
                              'service_begin(N,qs->multiplier,primes,used,qs->logbound/(log(qs->maxval_dbl)-qs->accept*log(2.0)))')
    text = fused.replace_once(text, '  ++fb_attempts;', '')
    text = fused.replace_once(text, '    ++fb_polys;', '#ifdef SERVICE_AUDIT\n    ++service_stats.polys;\n#endif')
    fun = 'mpqs' if v == 1 else 'mpqs3'
    field = '' if v == 1 else '_64'
    marker=f'    {fun}_sieve(qs);'
    return fused.replace_once(text,marker,marker+f"""
    if (fb_enabled && service_cap &&
        service_scan(qs->A{field},(int64_t)qs->B{field},qs->sievearray,qs->sievelen,
                     qs->disp,qs->Adiv_active,qs->nAdiv_total)) goto fused_done;
""")


def memory_inspector(source, v):
    """Size the native struct and the blocks its own destructor releases on Darwin."""
    kernel = "mpqs" if v==1 else "mpqs3"
    text = source.split(f"void kmpqs{v}_ctx_free(void *ctx)",1)[1].split("\n}",1)[0]
    native = re.findall(r"\bfree\(([^;]+?)\);",text)
    mpzs = re.findall(r"mpz_clear\((qs->\w+)\);",text)
    if "qs" not in native or len(mpzs)!=7 or "mpz_clear(qs->factors[i])" not in text:
        raise ValueError("unrecognized native destructor")
    return f"""
#include <malloc/malloc.h>
size_t service_struct{v}(void) {{ return sizeof({kernel}_ctx_t); }}
static size_t allocated_limbs{v}(mpz_srcptr z)
{{
    return z->_mp_alloc>0 ? malloc_size(z->_mp_d) : 0;
}}
size_t service_owned{v}(void *vctx)
{{
    {kernel}_ctx_t *qs=vctx;
    size_t result={"+".join("malloc_size("+x+")" for x in native)};
    result+={"+".join(f"allocated_limbs{v}("+x+")" for x in mpzs)};
    for (unsigned j=0;j<{kernel.upper()}_MAX_FACTORS;++j)
        result+=allocated_limbs{v}(qs->factors[j]);
    return result;
}}
"""


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('src','out','refs','gmp','flint','mpfr'):
        ap.add_argument(name,type=Path)
    ap.add_argument('--audit', action='store_true')
    ap.add_argument('--verify', action='store_true')
    ap.add_argument('--memory', action='store_true', help='Darwin, one process per selected policy')
    a=ap.parse_args()
    if a.memory and (a.audit or a.verify or sys.platform!='darwin'):
        ap.error('--memory requires Darwin and is separate from the counted and timed builds')
    src,out,refs=(p.resolve() for p in (a.src,a.out,a.refs))
    if src==out or src in out.parents: raise ValueError("build outside upstream")
    git=["git","-C",str(src)]
    if subprocess.check_output([*git,"rev-parse","HEAD"],text=True).strip()!=fused.PIN:
        raise ValueError("unexpected upstream SHA")
    subprocess.run([*git,"diff","--quiet",fused.PIN],check=True)
    out.mkdir(parents=True,exist_ok=True)
    (out/'moment_weights.h').write_text(scores.header())
    up=src/"factor/kmpqs"
    cc=[os.getenv("CC","cc"),"-std=gnu11","-O3","-DNDEBUG","-DKMPQS_NO_SIMD"]
    if a.audit: cc.append('-DSERVICE_AUDIT')
    if a.verify: cc.append('-DSERVICE_VERIFY')
    cc+=["-I"+str(p) for p in (HERE,out,up,src/'arith/limb',src/'include',src/'ytools',
                                 a.gmp/'include',a.flint/'include',a.mpfr/'include')]
    objects=[]
    for v in (1,3):
        name=f"kmpqs{v}"
        path=out/(name+'.c')
        original=(up/path.name).read_text()
        path.write_text(instrument(original,v)+(memory_inspector(original,v) if a.memory else ""))
        obj=out/(name+'.o')
        rename=['-D'+name+'_'+s+'=sr_'+name+'_'+s for s in ('run','ctx_new','ctx_free','row','param')]
        subprocess.run(cc+rename+['-c',str(path),'-o',str(obj)],check=True)
        objects.append(str(obj))
    driver=([str(HERE/'service_memory.c')] if a.memory else
            [str(HERE/'service_bench.c'),str(HERE/'service.c'),str(HERE.parent/'cfrac104/fused.c')])
    subprocess.run(cc+driver+[
                       *objects,str(refs/'kmpqs1.o'),str(refs/'kmpqs3.o'),str(refs/'stock/libasal_kmpqs.a'),
                       '-L'+str(a.gmp/'lib'),'-L'+str(a.flint/'lib'),'-lflint','-lgmp','-lm','-o',str(out/'bench')],check=True)


if __name__=='__main__': main()
