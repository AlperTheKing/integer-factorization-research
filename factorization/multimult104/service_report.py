"""Check ranked work, complete outputs, carryover schedule and aggregate time."""
import argparse
import csv
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean,median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from cfrac104.bench_report import records,ratio_interval
from trace_check import ranks

METHODS=("stock classic disabled online solo2x4 union2x4 solo2x16 union2x16 "
         "solo4x4 union4x4 solo4x16 union4x16").split()
COUNTERS="attempts missing r1 r2 r3 r4 k1 k2 k3 k4 rows prefix_rows promoted source source_rank workspace_B".split()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('manifest','audit','timing'):ap.add_argument(arg,type=Path)
    a=ap.parse_args()
    panel={r['n_hex']:r for r in records(a.manifest)}
    assert len(panel)==132 and {(int(r['seed']),int(r['id']),int(r['bits'])) for r in panel.values()}=={
        (s,i,72+i%33) for s in (105601,105607) for i in range(66)}
    work={}
    for r in records(a.audit):
        n,m=r['n_hex'],r['method']
        assert all(r[k]==panel[n][k] for k in ('bits','p_hex','q_hex','id','seed')) and (n,m) not in work and m in METHODS
        choices=ranks(int(n,16))
        if m not in ('stock','classic','disabled'):
            for j in range(4):
                value=int(r['k'+str(j+1)])
                if value: assert j<len(choices) and choices[j]==value
        if m in ('classic','disabled','online'):
            assert int(r['k'])==choices[0]
        if m.startswith(('union','solo')):
            limit=int(m.split('x')[1]); top=int(m.split('x')[0][-1])
            assert all(0<=int(r[f'r{j}'])<=limit*(j<=top) for j in range(2,5))
        work[n,m]=r
    assert len(work)==len(panel)*len(METHODS)
    ws=defaultdict(dict); cs=defaultdict(dict); order=defaultdict(dict)
    for r in records(a.timing):
        n,m=r['n_hex'],r['method'];key=(n,m);rep=int(r['rep']);slot=int(r['order'])
        assert all(r[k]==work[key][k] for k in ('seed','id','bits','p_hex','q_hex','fallback','k'))
        assert rep not in ws[key] and not any(int(r[z]) for z in COUNTERS)
        ws[key][rep]=int(r['wall_ns']);cs[key][rep]=int(r['cpu_ns'])
        assert slot not in order[n,rep]
        order[n,rep][slot]=m
    for n in panel:
        for m in METHODS: assert set(ws[n,m])==set(range(12))
        predecessors=Counter();slots=Counter()
        for rep in range(12):
            o=order[n,rep];assert set(o)==set(range(12))
            for j in range(12):
                slots[o[j],j]+=1
                if j: predecessors[o[j-1],o[j]]+=1
        assert len(predecessors)==132 and len(slots)==144 and set(predecessors.values())==set(slots.values())=={1}
        for m in METHODS:
            if m.startswith('union'):
                matched=work[n,'solo'+m[5:]]
                assert all(work[n,m][key]==matched[key] for key in ('r2','r3','r4','k2','k3','k4','prefix_rows'))
    out=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    out.writerow('group method n wall_us cpu_us classic_ratio classic_lo classic_hi matched matched_ratio matched_lo matched_hi fallback r1 r2 r3 r4 rows prefix promoted earlier_r1 tied_r1 later_r1 replay_hit online_hit native_hit workspace_peak'.split())
    for label,ns in [('all',list(panel)),*((str(seed),[n for n,v in panel.items() if int(v['seed'])==seed]) for seed in (105601,105607))]:
        for m in METHODS:
            pair=('solo'+m[5:] if m.startswith('union') else 'online' if m.startswith('solo') else
                  'disabled' if m=='online' else 'classic')
            wall=[median(ws[n,m].values())/1000 for n in ns]; cpu=[median(cs[n,m].values())/1000 for n in ns]
            ratios=[]
            for b in ('classic',pair):
                base=[median(ws[n,b].values())/1000 for n in ns]
                lo,hi=ratio_interval(base,wall);ratios.append([round(mean(base)/mean(wall),4),round(lo,4),round(hi,4)])
            split=[int(work[n,m]['r1'])-int(work[n,pair]['r1']) for n in ns]
            out.writerow([label,m,len(ns),round(mean(wall),3),round(mean(cpu),3),*ratios[0],pair,*ratios[1],
                          *(sum(int(work[n,m][k]) for n in ns) for k in ('fallback','r1','r2','r3','r4','rows','prefix_rows','promoted')),
                          sum(d<0 for d in split),sum(d==0 for d in split),sum(d>0 for d in split),
                          *(sum(int(work[n,m]['source'])==v for n in ns) for v in (2,1,3)),
                          max(int(work[n,m]['workspace_B']) for n in ns)])


if __name__=='__main__':main()
