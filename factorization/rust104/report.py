"""Validate the archived Rust measurements and summarize latency and throughput."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path
from statistics import mean, median
import sys

from bench import configs, SHIFTS


def records(path):
    with path.open() as fp:
        return list(csv.DictReader(fp,delimiter='\t'))


def interval(a,b):
    from random import Random
    rng=Random(105943)
    ratios=[]
    for _ in range(999):
        draws=rng.choices(range(len(a)),k=len(a))
        ratios.append(sum(a[i] for i in draws)/sum(b[i] for i in draws))
    ratios.sort()
    return ratios[24],ratios[974]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directory',type=Path)
    root=ap.parse_args().directory
    labels={r['n_hex']:r for r in records(root/'inputs.tsv')}
    groups={'all':list(labels),'hard-100-104':[n for n,r in labels.items() if int(r['bits'])>=100]}
    for seed in (105911,105923):groups[str(seed)]=[n for n,r in labels.items() if int(r['seed'])==seed]
    total=0
    common_digest=None
    out=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    out.writerow('phase group method workers inputs prefix_hits value unit control ratio lo hi interval efficiency cpu_ms peak_KiB'.split())
    for phase in ('scalar','batch','one-n'):
        runs={}
        for r in records(root/f'{phase}-runs.tsv'):
            m=r['method'];w=int(r['workers']);rep=int(r['rep']);key=m,w,rep
            assert key not in runs and r['phase']==phase and int(r['rotation'])==SHIFTS[rep]
            assert int(r['inputs'])==132 and int(r['reference_calls'])==132-int(r['prefix_hits'])
            assert int(r['brent_calls'])==int(r['trial_calls'])==0
            if common_digest is None:common_digest=r['result_sha256']
            assert common_digest==r['result_sha256'];runs[key]=r;total+=132
        cfg=configs(phase)
        assert set(runs)=={(m,w,rep) for _,m,w in cfg for rep in range(3)}
        if phase=='batch':
            for _,m,w in cfg:
                timed=[runs[m,w,i] for i in range(3)];base=[int(runs[m,1,i]['wall_ns']) for i in range(3)]
                ns=[int(r['wall_ns']) for r in timed];ratios=[x/y for x,y in zip(base,ns)];speed=median(base)/median(ns)
                assert len({r['prefix_hits'] for r in timed})==1
                out.writerow([phase,'all',m,w,132,timed[0]['prefix_hits'],f'{median(ns)/1e6:.3f}','ms/batch',f'{m}-pool1',
                    f'{speed:.4f}',f'{min(ratios):.4f}',f'{max(ratios):.4f}','3 paired repeats min/max',f'{speed/w:.4f}',
                    f"{median(int(r['process_cpu_ns']) for r in timed)/1e6:.3f}",int(median(int(r['peak_rss_bytes']) for r in timed)/1024)])
            continue
        data=defaultdict(dict);outcomes={}
        for row in records(root/f'{phase}-cases.tsv'):
            m=row['method'];n=row['n_hex'];rep=int(row['rep']);key=m,n
            assert rep not in data[key] and row['phase']==phase and all(row[k]==v for k,v in labels[n].items())
            assert row['trial']==row['brent']=='0' and row['prefix'] in ('0','1')
            if key in outcomes:assert outcomes[key]==row['prefix']
            outcomes[key]=row['prefix'];data[key][rep]=int(row['job_ns'])
        assert len(data)==len(labels)*len(cfg) and all(set(t)==set(range(3)) for t in data.values())
        agg={key:median(vals.values()) for key,vals in data.items()}
        for _,m,outer in cfg:
            base='direct' if phase=='scalar' or m.startswith('direct') else 'residue-128' if m.startswith('residue') else 'four-serial' if m.startswith('four-') else 'direct'
            w=(int(m.rsplit('-p',1)[1]) if '-p' in m and m!='four-parallel' else 4 if m=='four-parallel' else 1)
            batch=[runs[m,outer,i] for i in range(3)];assert all(int(r['prefix_hits'])==sum(int(outcomes[m,n]) for n in labels) for r in batch)
            for group,ns in groups.items():
                vals=[agg[m,n] for n in ns];controls=[agg[base,n] for n in ns];ratio=sum(controls)/sum(vals)
                lo,hi=interval(controls,vals) if m!=base else (1.,1.)
                cpu=f"{median(int(r['process_cpu_ns']) for r in batch)/1e6:.3f}" if group=='all' else ''
                rss=int(median(int(r['peak_rss_bytes']) for r in batch)/1024) if group=='all' else ''
                out.writerow([phase,group,m,w,len(ns),sum(int(outcomes[m,n]) for n in ns),f'{mean(vals)/1e3:.3f}','us/input',base,
                    f'{ratio:.4f}',f'{lo:.4f}',f'{hi:.4f}','paired-input bootstrap 95%',f'{ratio/w:.4f}',cpu,rss])
    assert total==24948


if __name__=='__main__': main()
