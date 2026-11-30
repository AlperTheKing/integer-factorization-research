"""Measure matched native signed-discriminant solvers on unfiltered and conditional panels."""
import argparse
from pathlib import Path
import os
import tempfile
from extra import direct,run
from measure import HERE,read,save

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('providers',type=Path)
    ap.add_argument('sample',choices=('original','unconditional','negative'))
    ap.add_argument('threads',choices=('1','2'))
    ap.add_argument('output',type=Path)
    ap.add_argument('--rss',action='store_true')
    args=ap.parse_args()
    variants=[direct(f'm{i}-{args.threads}',['retained'+args.threads],root=args.providers/f'm{i}')
              for i in range(4)]
    if args.sample=='original':
        run(variants,HERE/'inputs.tsv',args.output,rounds=3 if args.rss else 6,memory=args.rss)
    else:
        subset=[r for r in read(HERE/'signed_inputs.tsv') if r['group']==args.sample]
        assert subset
        # Fixed filter is part of the public panel definition. Preserve its hash in the run log.
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/f'{args.sample}.tsv'
            save(source,list(subset[0]),subset)
            run(variants,source,args.output,rounds=6,warmup=HERE/'inputs.tsv')
if __name__=='__main__':
    main()
