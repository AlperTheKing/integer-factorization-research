"""Paired wall-time comparisons of multiplier scores in complete factoring services."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'portfolio104'))
from analyze import read_results

POLICIES = ('FLINT','PARI','direct-KMPQS','YAFU-size-KMPQS','Edwards-default-KMPQS','width-prefix',
            'direct-layout-rank1','direct-moment0','direct-moment1/4',
            'width-layout-rank1','width-moment0','width-moment1/4')
SEEDS = ((104561,104579,104597),(104623,104639,104651))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('primary')
    ap.add_argument('replication')
    args=ap.parse_args()
    all_seen=set()
    print('# Ratios use means of per-input six-sample medians. Pooled populations have equal weight.')
    print('# Paired percentile intervals use 2,000 resamplings within each seed and population. No multiplicity adjustment.')
    print('cohort','population','inputs','control','candidate','control_wall_us','candidate_wall_us',
          'wall_ratio','boot_low','boot_high','cpu_ratio',sep='\t')
    for idx,path in enumerate((args.primary,args.replication)):
        names,cohorts,n_panels=read_results(path)
        if n_panels!=9 or tuple(names[j] for j in range(12)) != POLICIES:
            raise ValueError('unexpected methods or panel count')
        seeds={}
        with open(path) as f:
            rows=csv.DictReader((s for s in f if not s.startswith('#')),delimiter='\t')
            for r in rows:
                if r['method_id']=='0':
                    n=int(r['n_hex'],16)
                    if n in seeds or n in all_seen:
                        raise ValueError('duplicate input across cohorts')
                    seeds[n]=(int(r['seed']),r['panel'])
        all_seen.update(seeds)
        if set(s for s,_ in seeds.values())!=set(SEEDS[idx]) or len(seeds)!=288:
            raise ValueError('unexpected cohorts')
        cohorts['pooled']=[c for values in cohorts.values() for c in values]
        for pop in ('uniform','three-prime','two-prime','pooled'):
            cases=cohorts[pop]
            groups=defaultdict(list)
            for j,c in enumerate(cases):
                groups[seeds[c.n]].append(j)
            if any(len(ids)!=32 for ids in groups.values()):
                raise ValueError('wrong stratum size')
            wall=[[median(c.samples[m][0])/1000 for c in cases] for m in range(12)]
            cpu=[[median(c.samples[m][1])/1000 for c in cases] for m in range(12)]
            best=min(range(6),key=lambda m:sum(wall[m]))
            pairs=[(6,7),(6,8),(7,8),(9,10),(9,11),(10,11),(2,7),(2,8),(5,10),(5,11)]
            pairs+= [(best,m) for m in (7,8,10,11) if (best,m) not in pairs]
            rng=Random(112693)
            draws=[[i for ids in groups.values() for i in rng.choices(ids,k=len(ids))] for _ in range(2000)]
            sums={m:[sum(wall[m][i] for i in draw) for draw in draws] for m in {m for pair in pairs for m in pair}}
            for ref,m in pairs:
                lohi=sorted(x/y for x,y in zip(sums[ref],sums[m]))
                w,z=sum(wall[ref]),sum(wall[m])
                print(('primary','replication')[idx],pop,len(cases),names[ref],names[m],f'{w/len(cases):.3f}',
                      f'{z/len(cases):.3f}',f'{w/z:.4f}',f'{lohi[49]:.4f}',f'{lohi[1949]:.4f}',
                      f'{sum(cpu[ref])/sum(cpu[m]):.4f}',sep='\t')


if __name__ == '__main__':
    main()
