"""Summarize paired timings and compute an equal-rate randomized policy in expectation."""
import argparse
from collections import Counter
from pathlib import Path
import random
import statistics as st
from hybrid_shape_study import read, write
from qs_checkpoint_study import medians, WIDTHS, SHAPES

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    a=p.parse_args(); dest=lambda s:a.out/('qs_checkpoint-'+s)
    raw=read(dest('holdout.tsv.gz')); data=medians(raw)
    ids=sorted(n for n,m in data if m=='N')
    rawsets={n:{m:data[n,m] for m in 'NSAGR'} for n in ids}
    cases=[]; ratios=[]; cells=[]
    for n,obs in rawsets.items():
        base=obs['N']
        assert obs['S']['seen']=='0'
        for arm in 'AGR':
            for k in ('seen','positions','gained','pairs','stored','target','candidates'):
                assert base[k]==obs[arm][k]
            if obs[arm]['hit']=='1':assert obs['A']['hit']=='1'
        cases.append(dict(n_hex=n,bits=base['bits'],shape=base['shape'],seed=base['seed'],
                          **{k:int(base[k]) for k in ('seen','positions','gained','pairs','stored','target','candidates')},
                          gate=int(obs['G']['tried']),hash_gate=int(obs['R']['tried']),extra_hit=int(obs['A']['hit']),
                          block_ns=obs['A']['block_ns'],remaining_ns=base['remaining_ns'],
                          **{m:r['wall_ns'] for m,r in obs.items()}))
    rates={}
    for bits in WIDTHS:
        g=[r for r in cases if int(r['bits'])==bits and r['seen']]
        rates[bits]=st.mean(r['gate'] for r in g)
    for r in cases:
        rate=rates[int(r['bits'])] if r['seen'] else 0
        # Conditional on each width's observed count of gates, a random subset
        # of identical cardinality has this exact expected additive cost.
        r['expected_equal_rate_ns']=r['N'] + rate*(r['A']-r['N']) if r['seen'] else r['N']
    write(dest('per-input.tsv'),cases[0].keys(),cases)
    for bits in (*WIDTHS,0):
        g=[r for r in cases if not bits or int(r['bits'])==bits]
        for category in ('all','checkpoint','gate','other'):
            group=[r for r in g if category=='all' or r['seen'] and (category=='checkpoint' or
                    (category=='gate' and r['gate']==1) or (category=='other' and r['gate']==0))]
            if not group:continue
            s=dict(bits=bits or 'all',category=category,n=len(group),reached=sum(r['seen'] for r in group),
                   attempted=sum(r['gate'] for r in group),available_hits=sum(r['extra_hit'] for r in group),
                   gated_hits=sum(r['gate']*r['extra_hit'] for r in group),hash_tried=sum(r['hash_gate'] for r in group),
                   hash_hits=sum(r['hash_gate']*r['extra_hit'] for r in group))
            for m in (*'SNAGR','expected_equal_rate_ns'):
                s[m+'_us']=round(st.mean(r[m] for r in group)/1000,3)
            if category!='all':
                s['block_us']=round(st.mean(r['block_ns'] for r in group)/1000,3)
                s['remaining_us']=round(st.mean(r['remaining_ns'] for r in group)/1000,3)
                s['remaining_saved_if_hit_us']=round(st.mean(r['remaining_ns']*r['extra_hit'] for r in group)/1000,3)
            else:s.update(block_us='',remaining_us='',remaining_saved_if_hit_us='')
            cells.append(s)
    write(dest('summary.tsv'),cells[0].keys(),cells)
    for w in (0,*WIDTHS):
        g=[r for r in cases if not w or int(r['bits'])==w]
        keys=sorted(set((r['bits'],r['shape'],r['seed']) for r in g))
        groups=[[r for r in g if (r['bits'],r['shape'],r['seed'])==key] for key in keys]
        assert all(len(x)==8 for x in groups)
        pairs=[('S','G'),('N','G'),('A','G'),('R','G'),('S','N'),('N','A'),('N','R')]
        methods='SNAGR'
        rng=random.Random(917703)
        bootstrap={ab:[] for ab in pairs}
        for _ in range(3000):
            counts=Counter(id(r) for grp in groups for r in rng.choices(grp,k=len(grp)))
            total={m:sum(counts[id(r)]*r[m] for r in g) for m in methods}
            for ab in pairs: bootstrap[ab].append(total[ab[0]]/total[ab[1]])
        for a1,b in pairs:
            dist=sorted(bootstrap[a1,b])
            ratios.append(dict(bits=w or 'all',n=len(g),numerator=a1,denominator=b,
                               ratio=round(sum(r[a1] for r in g)/sum(r[b] for r in g),6),
                               lo95=round(dist[75],6),hi95=round(dist[2924],6)))
    write(dest('ratios.tsv'),ratios[0].keys(),ratios)

if __name__=='__main__':main()
