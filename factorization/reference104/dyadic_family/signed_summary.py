"""Report paired latency estimates for complete signed-discriminant services."""
import argparse
from collections import Counter
from pathlib import Path
from statistics import mean
from measure import read,save
from report import medians,paired

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('output',type=Path)
    a=ap.parse_args()
    result=[]
    for folder in (a.folder,a.folder/'replication'):
        for f in sorted([*folder.glob('sign-*.tsv.gz'),*folder.glob('compare-*.tsv.gz')]):
            experiment,sample,workers=f.name.removesuffix('.tsv.gz').split('-')
            values,shapes,_=medians(read(f))
            arms=sorted({arm for arm,n in values})
            references=['m0-'+workers,'m1-'+workers] if experiment=='sign' else ['balanced0','general0']
            for scope,ids in [('all',list(shapes)),*((str(bits),[n for n,(b,_) in shapes.items() if b==bits])
                                for bits in sorted({b for b,_ in shapes.values()}))]:
                for base in references:
                    for arm in arms:
                        ratio,lo,hi=paired(ids,shapes,values,base,arm)
                        result.append(dict(series='replication' if folder!=a.folder else 'first',experiment=experiment,
                                    sample=sample,workers=workers,scope=scope,arm=arm,reference=base,inputs=len(ids),
                                    wall_us=f'{mean(values[arm,n] for n in ids):.3f}',
                                    ratio=f'{ratio:.5f}',lo95=f'{lo:.5f}',hi95=f'{hi:.5f}'))
    save(a.output,list(result[0]),result)
if __name__=='__main__':
    main()
