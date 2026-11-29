"""Build two additional timed kernels without work counters, retaining identical scoring."""
import argparse
import os
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
LINES=('  ++ad_stats.attempts;','    ++ad_stats.polys;','    ad_stats.positions += qs->sievelen;',
       '    ad_stats.survivors += ev;')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('classical','native','out'):
        ap.add_argument(arg,type=Path)
    args=ap.parse_args()
    classical,native,out=(getattr(args,key).resolve() for key in ('classical','native','out'))
    out.mkdir(parents=True,exist_ok=True)
    src=Path(os.environ['YAFU_SRC'])
    includes=[HERE,native,src/'factor/kmpqs',src/'arith/limb',src/'ytools',src/'include']
    includes.extend(Path(os.environ[p])/'include' for p in ('GMP_PREFIX','FLINT_PREFIX','MPFR_PREFIX'))
    cc=[os.environ.get('CC','cc'),'-std=gnu11','-O3','-DNDEBUG','-DKMPQS_NO_SIMD',*('-I'+str(x) for x in includes)]
    objs=[]
    for v in (1,3):
        prefix=f'kmpqs{v}'
        s=(native/f'ad_{prefix}.c').read_text()
        for line in LINES:
            if s.count(line)!=1:
                raise ValueError(f'cannot find distinct native counter {line}')
            s=s.replace(line,'')
        tail='} mpqs_ctx_t;' if v==1 else '} mpqs3_ctx_t;'
        field='  AdicPlan ad_plan;\n'
        if s.count(field)!=1 or s.count(tail)!=1:
            raise ValueError('unexpected upstream context layout')
        s=s.replace(field,'').replace(tail,field+tail)
        if 'ad_stats' in s:
            raise ValueError('unremoved counter')
        local=out/f'silent_{prefix}.c'
        local.write_text(s)
        obj=local.with_suffix('.o')
        rename=[f'-D{prefix}_{name}=silent_{prefix}_{name}' for name in ('ctx_new','ctx_free','run','param','row')]
        subprocess.run([*cc,*rename,'-c',str(local),'-o',str(obj)],check=True)
        objs.append(str(obj))
    # The build driver forwards extra arguments, including the sensitivity macro, to the compiler.
    subprocess.run(['sh','bench_build.sh',str(classical),str(native),str(out/'bench'),'bench_modes.h',
                    '-DADIC_SENSITIVITY',*objs],cwd=HERE,check=True)


if __name__=='__main__':
    main()
