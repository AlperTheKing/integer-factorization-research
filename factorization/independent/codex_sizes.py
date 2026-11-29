"""Measure the private C struct sizes in the same scalar generated sources as each DSO."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('reference','dyadic','dyadic_state','stride'):
        ap.add_argument(name,type=Path)
    args=ap.parse_args()
    src=Path(os.environ['YAFU_SRC'])
    gmp=Path(os.environ['GMP_PREFIX'])
    includes=[HERE.parent/'adic104',HERE.parent/'window104',args.dyadic_state,src/'factor/kmpqs',
              src/'arith/limb',src/'ytools',src/'include',gmp/'include']
    cc=[os.environ.get('CC','cc'),'-std=gnu11','-O1','-DKMPQS_NO_SIMD',*('-I'+str(p) for p in includes)]
    variants=[('reference',args.reference,'',[]),
              ('codex-dyadic',args.dyadic,'silent_',[args.dyadic_state/'native_adic.o']),
              ('codex-even-every2',args.stride,'',[args.stride/'native_adic.o'])]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for name,directory,prefix,objects in variants:
            sizes=[]
            for v,struct in ((1,'mpqs_ctx_t'),(3,'mpqs3_ctx_t')):
                source=(directory/f'{prefix}kmpqs{v}.c').resolve()
                probe=root/'probe.c'
                probe.write_text(f'#include "{source}"\n#include <stdio.h>\n'
                                 'unsigned lp_policy=1,lp_observed;\n'
                                 f'int main(void) {{ printf("%zu\\n",sizeof({struct})); return 0; }}\n')
                exe=root/'probe'
                subprocess.run([*cc,str(probe),*map(str,objects),str(args.reference/'stock/libasal_kmpqs.a'),
                                '-L'+str(gmp/'lib'),'-lgmp','-lm','-o',str(exe)],check=True)
                sizes.append(int(subprocess.check_output([exe],text=True)))
            print(name,*sizes,sep='\t')


if __name__=='__main__': main()
