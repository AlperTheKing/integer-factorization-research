"""Expose and clip the pinned 0.5.2 native general policy before its SIQS call."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/'tifa104'))
from build_variant import compile_objects, source_root

def sha(path): return sha256(path.read_bytes()).hexdigest()

def one(text,old,new):
    if text.count(old)!=1: raise ValueError(('expected one match',old,text.count(old)))
    return text.replace(old,new)

def prepare_sources(a):
    lib=source_root(a.stock)/'lib'
    dispatch=lib/'algo/src/tifa_factor.c'
    sched=lib/'utils/src/ecm_schedule.c'
    if sha(dispatch)!='41785da1bec66c873dfae0e2339ae059f95b0440a588fa2a82f95e8b2ffca390' or sha(sched)!='3b3a7f0f4b034421b50cca14150751ae13bbdd4f9caf11abb1bd6aee05369641':
        raise ValueError('native general dispatch or scheduler changed')
    d,s=dispatch.read_text(),sched.read_text()
    d='extern _Thread_local unsigned prelude_hit_stage;\n'+d
    marker='    siqs_params_t params;\n    set_siqs_params_to_default(n, &params);\n    return siqs_impl(factors, multis, n, &params, mode);'
    d=one(d,marker,'    return NO_FACTOR_FOUND; /* prelude ends at native SIQS entry */')
    d=one(d,'    if (mpz_perfect_power_p(n)) {','    if (mpz_perfect_power_p(n)) {\n        prelude_hit_stage = 2;')
    s=one(s,'#include "ecm_schedule.h"','#include "ecm_schedule.h"\nextern _Thread_local uint32_t prelude_max_curves;\nextern _Thread_local unsigned prelude_hit_stage;')
    s=one(s,'    uint32_t curves;\n    bool     whole_first_level;',
          '    uint32_t curves;\n    uint32_t remaining;\n    bool     whole_first_level;')
    s=one(s,'    it->spent       = 0;','    it->remaining   = UINT32_MAX;\n    it->spent       = 0;')
    s=one(s,'                       uint32_t* const level) {',
          '                       uint32_t* const level) {\n    if (!it->remaining) return false;')
    marker='        it->spent += curves * curve;'
    s=one(s,marker,'''        /* Only truncate an already-admitted native level. */
        if (curves > it->remaining) curves = it->remaining;
        it->remaining -= curves;
'''+marker)
    start=s.index('bool ecm_schedule_prepass(mpz_t g,')
    end=s.index('//-----------------',start)
    block=s[start:end]
    block=one(block,'        return true;','        prelude_hit_stage = 3;\n        return true;')
    block=one(block,'    const double half =','    if (!prelude_max_curves) return false;\n    const double half =')
    old='''    if (tifa_threads() > 1) {
        return run_levels_threaded(g, n, schedule, &it);
    }
    return run_levels(g, n, schedule, &it);'''
    block=one(block,old,'''    it.remaining = prelude_max_curves;
    const bool hit = tifa_threads() > 1 ? run_levels_threaded(g, n, schedule, &it)
                                        : run_levels(g, n, schedule, &it);
    if (hit) prelude_hit_stage = 4;
    return hit;''')
    s=s[:start]+block+s[end:]
    s=one(s,'p.first[p.nlevels] + levels[i].ncurves','p.first[p.nlevels] + it->curves')
    pos=s.rindex('#endif')
    s=s[:pos]+'''
__attribute__((visibility("default"))) unsigned prelude_native_curves(mpz_srcptr n) {
    if (!n || mpz_sgn(n)<=0 || mpz_even_p(n) || mpz_sizeinbase(n,2)<132 || mpz_sizeinbase(n,2)>192)
        return 0;
    /* next_level consults only schedule->nlevels and the immutable level table. */
    ecm_schedule_t shape = {0};
    while (shape.nlevels < NLEVELS && levels[shape.nlevels].fbits - 5 < 60)
        ++shape.nlevels;
    level_iter_t it;
    unsigned count=0, i;
    init_level_iter(&it,n,0,60,0.2,true,false);
    while (next_level(&it,&shape,&i)) count+=it.curves;
    return count;
}
''' +s[pos:]
    return {'tifa_factor.c':d,'ecm_schedule.c':s}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=Path('/private/tmp/qs-wide-prefix'))
    ap.add_argument('--stock',type=Path,default=Path('/private/tmp/tifa104-release052-study/stock052'))
    ap.add_argument('--retained',type=Path,default=Path('/private/tmp/tifa104-root-product-052-power8-v1/libtifa-root-product.a'))
    ap.add_argument('--ref',type=Path,default=Path('/private/tmp/parallel-ref-01'))
    a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((a.ref/'build.json').read_text())
    assert sha(a.retained)==manifest['input_archives'][1]
    for o in ('tifa_factor.c.o','ecm_schedule.c.o'):
        assert subprocess.check_output(['ar','p',a.retained,o])==subprocess.check_output(['ar','p',a.stock/'build/lib/libtifa.a',o])
    sources=prepare_sources(a)
    objects=compile_objects(a.stock,a.out/'objects',sources)
    cmd=next(c.copy() for c in manifest['commands'] if c[-1].endswith('/retained.dylib'))
    i=cmd.index('-Wl,-exported_symbol,_parallel_factor')
    cmd[i:i+1]=['-Wl,-exported_symbol,_prelude_factor','-Wl,-exported_symbol,_prelude_native_curves']
    i=next(i for i,v in enumerate(cmd) if v.endswith('/parallel_ref.c'))
    cmd[i:i+2]=[str(HERE/'prelude.c'),*map(str,objects),str(a.retained)]
    out=a.out/'prelude.dylib'
    cmd[-1]=str(out)
    subprocess.run(cmd,check=True)
    info=dict(library=sha(out),archive=sha(a.retained),command=cmd,
              sources={name:sha256(body.encode()).hexdigest() for name,body in sources.items()},
              adapter=sha(HERE/'prelude.c'),builder=sha(Path(__file__)))
    (a.out/'prelude-build.json').write_text(json.dumps(info,indent=2)+'\n')
    print(out, info['library'])
if __name__=='__main__': main()
