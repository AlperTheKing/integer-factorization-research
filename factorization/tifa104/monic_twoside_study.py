"""Freeze the two exact relation sources, compare full calls, and record their work."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
import random
import statistics as stats

import bench
import ext_study
from joint_holdout import GRID_SHA
from memory import run as memory

HERE = Path(__file__).resolve().parent
SEEDS = tuple(range(708929, 708939))
ARMS = ('stock','base','monic','multiple')


def panel80(path):
    with path.open() as f:
        panel = list(csv.DictReader(f, delimiter='\t'))
    assert len(panel) == len({r['n_hex'] for r in panel}) == 40
    for row in panel:
        n,p,q = (int(row[k],16) for k in ('n_hex','p_hex','q_hex'))
        assert 1<p<q and p*q==n and n.bit_length()==int(row['bits'])==80
    return panel


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('freeze','measure','summarize','memory'))
    for k in ('build','stock','grid','pari','out'):
        ap.add_argument(k,type=lambda x:Path(x).resolve())
    a = ap.parse_args()
    refs = {e:a.build/e for e in ARMS}
    refs['stock'] = a.stock
    out = lambda name: a.out / ('monic_twoside-'+name)
    pins = dict(arms={e:bench.sha(path) for e,path in refs.items()}, grid=bench.sha(a.grid),
                seeds=SEEDS, widths=[80], blocks=48, width=1536, bound=16384, odd_base=96,
                holdout='Two factors of generated 80-bit products, one software thread. Eight balanced arm orders. All fallbacks and primality checks paid.',
                sources={p.name:bench.sha(p) for p in [HERE/'monic_twoside.rs',HERE/'monic_twoside_bridge.c',
                  HERE/'monic_twoside_build.py',Path(__file__)]})
    assert pins['grid'] == GRID_SHA
    if a.action=='freeze':
        a.out.mkdir()
        with out('freeze.json').open('x') as f: json.dump(pins,f,indent=2)
        ext_study.SEEDS,ext_study.WIDTHS=SEEDS,(80,)
        fresh=ext_study.generate(a.pari)
        new={r['n_hex'] for r in fresh}
        for p in HERE.parent.glob('**/*inputs*.tsv'):
            if p.name=='monic_twoside-inputs.tsv':continue
            with p.open() as h:
                old=csv.DictReader((s for s in h if not s.startswith('#')),delimiter='\t')
                if old.fieldnames and 'n_hex' in old.fieldnames:
                    assert all(r['n_hex'].lower().removeprefix('0x') not in new for r in old),p
        out('inputs.tsv').write_text(ext_study.payload(fresh))
        return
    assert json.loads(json.dumps(pins))==json.loads(out('freeze.json').read_text())
    panels={'existing':panel80(HERE/'square_tail-stage-inputs.tsv'),'fresh':panel80(out('inputs.tsv'))}
    if a.action=='memory':
        import os
        os.environ['TIFA_TUNING_DIR']=str(a.grid.parent)
        panel=panels['fresh']
        data=ext_study.payload(panel).encode()
        values=[(arm,rep,memory(refs[arm],data,panel)) for arm in ARMS for rep in range(4)]
        bench.write_table(out('rss.tsv'),'arm repeat peak_bytes',values)
        return
    if a.action=='measure':
        orders=[]
        for i in range(4):
            order=ARMS[i:]+ARMS[:i]
            orders.extend((order,order[::-1]))
        with gzip.open(out('cases.tsv.gz'),'xt') as o:
            w=csv.writer(o,delimiter='\t',lineterminator='\n')
            w.writerow('panel round slot arm n_hex fallback probe blocks rows dependencies wall_ns cpu_ns'.split())
            for name,panel in panels.items():
                for i,order in enumerate(orders):
                    cells=panel[i*7%40:]+panel[:i*7%40]
                    if i%2:cells=cells[::-1]
                    for slot,arm in enumerate(order):
                        rows,diag=ext_study.call(refs[arm],cells,a.grid.parent)
                        if arm in ('stock','base'):
                            assert not diag
                            work=[[-1,0,0,0]]*len(rows)
                        else:
                            work=[]
                            for r,line in zip(rows,diag.splitlines(),strict=True):
                                n,*status=line.split()
                                assert n==r['n_hex']
                                work.append(list(map(int,status)))
                        for r,s in zip(rows,work,strict=True):
                            w.writerow([name,i,slot,arm,r['n_hex'],r['fallback'],*s,r['wall_ns'],r['cpu_ns']])
        return
    work=defaultdict(set)
    by=defaultdict(list)
    with gzip.open(out('cases.tsv.gz'),'rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            key=(r['panel'],r['arm'],r['n_hex'])
            assert r['fallback']=='0'
            by[key].append(int(r['wall_ns']))
            work[key].add(tuple(int(r[k]) for k in ('probe','blocks','rows','dependencies')))
    result=[]
    rng=random.Random(601237)
    for name,panel in panels.items():
        nums=[r['n_hex'] for r in panel]
        for arm in ARMS:
            times=[]
            totals=[0]*4
            for n in nums:
                key=name,arm,n
                vals=by[key]
                assert len(vals)==8 and len(work[key])==1
                times.append((stats.median(by[name,'base',n]),stats.median(vals)))
                totals=[a+b for a,b in zip(totals,next(iter(work[key])))]
            num,den=map(stats.mean,zip(*times))
            ratios=[]
            for _ in range(4000):
                a1,b1=map(sum,zip(*rng.choices(times,k=40)))
                ratios.append(a1/b1)
            ratios.sort()
            result.append((name,arm,len(nums),*totals,round(den/1000,4),round(num/den,6),
                           round(ratios[100],6),round(ratios[3899],6)))
    bench.write_table(out('summary.tsv'),'panel arm n prefix_splits blocks qualifying_rows dependencies mean_us base_div_arm lo95 hi95',result)


if __name__=='__main__':main()
