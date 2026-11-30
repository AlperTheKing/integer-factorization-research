"""Rotate complete signed solvers and independent references on the same stream."""
import argparse
from pathlib import Path
import tempfile
from extra import direct,run
from measure import HERE,read,save

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('group',choices=('unconditional','negative','original'))
    ap.add_argument('threads',type=int,choices=(1,2))
    ap.add_argument('output',type=Path)
    ap.add_argument('--panel',type=Path,default=HERE/'signed_inputs.tsv')
    ap.add_argument('--general',type=Path,default=Path('/private/tmp/qs-native-signed01'))
    ap.add_argument('--balanced',type=Path,default=Path('/private/tmp/qs-native-signedbalanced01'))
    ap.add_argument('--fused',type=Path)
    ap.add_argument('--fused-balanced',type=Path)
    a=ap.parse_args()
    w=str(a.threads)
    arms=[direct(hint+str(mode),['retained'+w],root=folder/f'm{mode}')
          for hint,folder in [('general',a.general),('balanced',a.balanced)] for mode in (0,3)]
    if a.fused: arms.append(direct('fused_general',['retained'+w],root=a.fused))
    if a.fused_balanced: arms.append(direct('fused_balanced',['retained'+w],root=a.fused_balanced))
    controls=('stock1','sieve','msiqs1','flint1','parifactor1') if w=='1' else ('stock2','sieve2')
    arms.extend(direct(m,[m]) for m in controls)
    rows=read(a.panel)
    if a.group=='original':
        input_file=HERE/'inputs.tsv'
        run(arms,input_file,a.output,rounds=6)
    else:
        subset=[r for r in rows if r['group']==a.group]
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/f'{a.group}.tsv'
            save(src,list(subset[0]),subset)
            run(arms,src,a.output,rounds=6,warmup=HERE/'inputs.tsv')

if __name__=='__main__':
    main()
