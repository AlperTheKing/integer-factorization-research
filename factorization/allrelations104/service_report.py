"""Validate the public benchmark and summarize paired complete elapsed times."""
import argparse
import csv
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean,median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from cfrac104.bench_report import records,ratio_interval

METHODS="stock classic disabled online single4 double4 single16 double16".split()
COUNTS="fallback attempts polys visits inspected wide one two square native online".split()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('manifest','work','timing'): ap.add_argument(arg,type=Path)
    args=ap.parse_args()
    panel={r['n_hex']:r for r in records(args.manifest)}
    assert len(panel)==132 and set((int(r['seed']),int(r['id']),int(r['bits'])) for r in panel.values())=={
        (s,i,72+i%33) for s in (105407,105409) for i in range(66)}
    work={}
    for r in records(args.work):
        key=(r['n_hex'],r['method'])
        assert key not in work and key[0] in panel and key[1] in METHODS
        ref=panel[key[0]]
        assert all(r[k]==ref[k] for k in ('p_hex','q_hex','seed','id','bits'))
        work[key]=r
    assert len(work)==len(panel)*len(METHODS)
    ws=defaultdict(dict)
    cs=defaultdict(dict)
    slots=defaultdict(Counter)
    for r in records(args.timing):
        key=(r['n_hex'],r['method'])
        ref=work[key]
        assert all(ref[k]==r[k] for k in ('seed','id','bits','p_hex','q_hex','k','fallback'))
        rep=int(r['rep'])
        assert rep not in ws[key] and not any(int(r[k]) for k in COUNTS[1:])
        ws[key][rep]=int(r['wall_ns'])
        cs[key][rep]=int(r['cpu_ns'])
        slots[key][int(r['order'])]+=1
    for key in work:
        assert set(ws[key])==set(range(8)) and slots[key]==Counter(range(8))
    for n in panel:
        assert len({work[n,m]['k'] for m in METHODS[1:]})==1
        assert work[n,'classic']['fallback']==work[n,'disabled']['fallback']
    writer=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    writer.writerow(['group','method','n','wall_us','cpu_us','classic_ratio','classic_lo','classic_hi',
                     'paired_baseline','paired_ratio','paired_lo','paired_hi',*COUNTS])
    for group,ns in [('all',list(panel)),*( (str(seed),[n for n,r in panel.items() if int(r['seed'])==seed]) for seed in (105407,105409)),
                     *( (f'{a}-{b}',[n for n,r in panel.items() if a<=int(r['bits'])<=b]) for a,b in ((72,81),(82,91),(92,104)))]:
        for m in METHODS:
            wall=[median(ws[n,m].values())/1000 for n in ns]
            cpu=[median(cs[n,m].values())/1000 for n in ns]
            comparisons=[]
            paired={'disabled':'classic','online':'disabled','single4':'online','double4':'single4','single16':'online','double16':'single16'}.get(m,'classic')
            for other in ('classic',paired):
                baseline=[median(ws[n,other].values())/1000 for n in ns]
                lo,hi=ratio_interval(baseline,wall)
                comparisons.append([round(sum(baseline)/sum(wall),4),round(lo,4),round(hi,4)])
            writer.writerow([group,m,len(ns),round(mean(wall),3),round(mean(cpu),3),*comparisons[0],paired,*comparisons[1],
                             *(sum(int(work[n,m][k]) for n in ns) for k in COUNTS)])


if __name__=='__main__':main()
