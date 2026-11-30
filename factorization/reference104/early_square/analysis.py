"""Analyze matched input medians, paired bootstrap intervals, worker scaling and resource use."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random
from statistics import mean,median
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from wider_sign.study import read,save
from panel_cases import WIDTHS,SEEDS,PER_STRATUM
from benchmark import ARMS,NATIVE

METRICS=('wall_ns','cpu_ns','factor_ns','a4_ns')
CONTRASTS=(('stock','early4'),('stock','bids'),('bids','deferred'),('stock','deferred'),
           *((c,a) for c in ('tifa','stock_msiqs') for a in NATIVE),('stock_msiqs','tifa'))


def ratio_interval(draws,a,b):
    ratios=sorted(sum(a[i] for i in draw)/sum(b[i] for i in draw) for draw in draws)
    return tuple(round(v,6) for v in (sum(a)/sum(b),ratios[124],ratios[4874]))


def main():
    raw=read(HERE/'calls.tsv.gz');blocks=read(HERE/'blocks.tsv');panel=read(HERE/'inputs.tsv')
    nstr={r['n_hex']:(int(r['bits']),int(r['seed'])) for r in panel if r['group']=='balanced'}
    vals=defaultdict(list);status=Counter()
    for r in raw:
        w,cap,arm,n=int(r['bits']),int(r['workers']),r['arm'],r['n_hex']
        assert nstr[n]==(w,int(r['seed'])) and arm in ARMS and cap in (1,2)
        assert int(r['p_hex'],16)*int(r['q_hex'],16)==int(n,16) and {r['p_status'],r['q_status']}<={'1','2'}
        assert 0<int(r['a4_ns']) and 0<int(r['factor_ns']) and int(r['factor_ns'])+int(r['a4_ns'])<=int(r['wall_ns'])
        vals[n,cap,arm].append(r);status.update((r['p_status'],r['q_status']))
    assert len(blocks)==108 and len(nstr)==18
    if len(raw)!=648 or len(vals)!=18*2*6 or any(b['status']!='0' or b['requested']!=b['returned'] for b in blocks):
        counts=Counter((r['arm'],int(r['workers']),int(r['bits'])) for r in raw)
        cover=[dict(arm=a,workers=c,bits=b,measured=counts[a,c,b],planned=18) for a in ARMS for c in (1,2) for b in WIDTHS]
        save(HERE/'results_coverage.tsv',list(cover[0]),cover)
        print('Incomplete paired panel; coverage archived, no ratios issued.');return
    assert all(sorted(int(q['repeat']) for q in rs)==[0,1,2] for rs in vals.values())
    assert all(b['status']=='0' and b['requested']==b['returned']=='7' for b in blocks)
    mid={k:{m:median(int(r[m]) for r in rs) for m in METRICS} for k,rs in vals.items()}
    sums=[];ratios=[];scaling=[]
    for width in (0,*WIDTHS):
        ns=sorted(n for n,(bits,_) in nstr.items() if width in (0,bits));strata=defaultdict(list)
        for i,n in enumerate(ns):strata[nstr[n]].append(i)
        assert {len(v) for v in strata.values()}=={PER_STRATUM}
        rng=random.Random('early-square-strata-bootstrap/'+str(width))
        draws=[[i for g in strata.values() for i in rng.choices(g,k=len(g))] for _ in range(5000)]
        pools={}
        for cap in (1,2):
            for arm in ARMS:
                collected=[mid[n,cap,arm] for n in ns];key=dict(bits=width or 'all',workers=cap,arm=arm,inputs=len(ns))
                for m in METRICS:key[m[:-3]+'_ms']=round(mean(v[m] for v in collected)/1e6,6)
                group=[b for b in blocks if int(b['workers'])==cap and b['arm']==arm and width in (0,int(b['bits']))]
                key['max_block_rss_MiB']=round(max(int(b['peak_rss_bytes']) for b in group)/2**20,4)
                busy=[float(b['host_busy_pct']) for b in group if b['host_busy_pct']]
                key['mean_block_busy_pct']=round(mean(busy),3) if busy else ''
                key['blocks_with_load_reading']=len(busy)
                pools[arm,cap]=[v['wall_ns'] for v in collected];sums.append(key)
            for base,cand in CONTRASTS:
                r,lo,hi=ratio_interval(draws,pools[base,cap],pools[cand,cap]); wins=sum(a>b for a,b in zip(pools[base,cap],pools[cand,cap]))
                ratios.append(dict(bits=width or 'all',workers=cap,reference=base,candidate=cand,inputs=len(ns),
                                   ratio=r,lo=lo,hi=hi,candidate_faster_inputs=wins))
        for arm in ARMS:
            r,lo,hi=ratio_interval(draws,pools[arm,1],pools[arm,2]);cpu=[mean(mid[n,c,arm]['cpu_ns'] for n in ns) for c in (1,2)]
            scaling.append(dict(bits=width or 'all',arm=arm,inputs=len(ns),one_over_two_wall=r,lo=lo,hi=hi,
                                two_over_one_cpu=round(cpu[1]/cpu[0],6)))
    for name,rows in [('summary',sums),('ratios',ratios),('summary_scaling',scaling)]:save(HERE/f'{name}.tsv',list(rows[0]),rows)
    print('Complete',len(raw),'A4-checked requests;',dict(status),'per-factor verdicts')

if __name__=='__main__':main()
