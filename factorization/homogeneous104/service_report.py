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


METHODS=("stock classic disabled online integer4x1 slope4x1 integer4x4 slope4x4 "
         "integer16x1 slope16x1 integer16x4 slope16x4").split()
COUNTERS="attempts native_polys side_polys bands slots painted primitive_slots qualified side_rows native_rows source workspace_B".split()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('manifest','audit','timing'):ap.add_argument(arg,type=Path)
    a=ap.parse_args()
    panel={r['n_hex']:r for r in records(a.manifest)}
    assert len(panel)==132 and {(int(r['seed']),int(r['id']),int(r['bits'])) for r in panel.values()}=={
        (s,i,72+i%33) for s in (105701,105709) for i in range(66)}
    work={}
    for r in records(a.audit):
        n,m=r['n_hex'],r['method']
        assert all(r[k]==panel[n][k] for k in ('bits','p_hex','q_hex','id','seed')) and (n,m) not in work and m in METHODS
        assert int(r['primitive_slots']) <= int(r['painted']) <= int(r['slots'])
        assert int(r['side_rows']) <= int(r['qualified']) <= int(r['primitive_slots'])
        if m.startswith('integer'):
            assert int(r['painted'])==int(r['slots'])==int(r['primitive_slots'])
        if m.startswith('slope'):
            assert int(r['painted'])<int(r['slots'])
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
        for m in METHODS[1:]:
            assert work[n,m]['k']==work[n,'classic']['k']
        for m in (name for name in METHODS if name.startswith('slope')):
            arow=work[n,m]; brow=work[n,'integer'+m[5:]]
            if arow['source']!='2' and brow['source']!='2':
                assert arow['slots']==brow['slots'] and arow['bands']==brow['bands']
    out=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    out.writerow('group method n wall_us cpu_us classic_ratio classic_lo classic_hi matched matched_ratio matched_lo matched_hi fallback attempts native_polys side_polys bands slots painted primitive qualified side_rows native_rows side_splits workspace_peak'.split())
    for label,ns in [('all',list(panel)),*((str(seed),[n for n,v in panel.items() if int(v['seed'])==seed]) for seed in (105701,105709))]:
        for m in METHODS:
            pair=('integer'+m[5:] if m.startswith('slope') else 'online' if m.startswith('integer') else
                  'disabled' if m=='online' else 'classic')
            wall=[median(ws[n,m].values())/1000 for n in ns]; cpu=[median(cs[n,m].values())/1000 for n in ns]
            ratios=[]
            for b in ('classic',pair):
                base=[median(ws[n,b].values())/1000 for n in ns]
                lo,hi=ratio_interval(base,wall);ratios.append([round(mean(base)/mean(wall),4),round(lo,4),round(hi,4)])
            out.writerow([label,m,len(ns),round(mean(wall),3),round(mean(cpu),3),*ratios[0],pair,*ratios[1],
                          *(sum(int(work[n,m][k]) for n in ns) for k in ('fallback','attempts','native_polys','side_polys','bands','slots','painted','primitive_slots','qualified','side_rows','native_rows')),
                          sum(work[n,m]['source']=='2' for n in ns),max(int(work[n,m]['workspace_B']) for n in ns)])


if __name__=='__main__':main()
