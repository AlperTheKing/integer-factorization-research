"""Summarize replication costs and validate the phase-level work counts."""
import argparse
import csv
from collections import Counter,defaultdict
from math import ceil
from pathlib import Path
from statistics import mean,median
import random


def read(path):
    with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))


def route(row):
    return 'residue-128' if row['method'].startswith('residue') else 'direct'


def pct95(vals):
    return sorted(vals)[ceil(.95*len(vals))-1]


def grouped(rows,key):
    out=defaultdict(list)
    for r in rows:out[key(r)].append(r)
    return out


def aggregate(out):
    raw=read(out/'replication_runs.tsv')
    details=read(out/'replication_cases.tsv')
    external=read(out/'replication_external.tsv')
    labels={r['n_hex']:r for r in read(out/'replication_inputs.tsv')}
    controls=grouped(external,lambda r:r['n_hex'])
    reference={h:median([int(r['wall_ns']) for r in rr]) for h,rr in controls.items()}
    if any(len(v)!=9 for v in controls.values()) or labels.keys()!=reference.keys():raise ValueError('bad control coverage')
    timings=grouped(raw,lambda r:(r['phase'],route(r),int(r['workers'])))
    cases=grouped(details,lambda r:(r['phase'],route(r),int(r['workers']),r['n_hex']))
    if len(timings)!=26 or any(len(v)!=3 for v in timings.values()) or len({r['result_sha256'] for r in raw})!=1:
        raise ValueError('unexpected timing population or returned factors')
    med_job={k:median([int(r['job_ns']) for r in rows]) for k,rows in cases.items()}
    fields=("phase method workers inputs native_wall_ms native_wall_min_ms native_wall_max_ms "
            "process_wall_ms process_cpu_ms max_peak_rss_mib factors_per_second speedup_vs_one efficiency "
            "mean_input_median_us p95_input_median_us prefix_hits_per_run brent_calls_per_run trial_calls_per_run").split()
    with (out/'replication_summary.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(fields)
        for (phase,m,workers),rr in sorted(timings.items(),key=lambda x:(('scalar','batch','one-n').index(x[0][0]),x[0][1],x[0][2])):
            wall=[int(r['wall_ns']) for r in rr]
            baseline=[int(r['wall_ns']) for r in timings[phase,m,1]]
            per=[med_job[phase,m,workers,h] for h in labels] if phase!='batch' else []
            base_per=[med_job[phase,m,1,h] for h in labels] if phase!='batch' else []
            rate=median(baseline)/median(wall) if phase=='batch' else mean(base_per)/mean(per)
            counts=[]
            for k in ('prefix_hits','brent_calls','trial_calls'):
                events={int(r[k]) for r in rr}
                if len(events)!=1:raise ValueError('nondeterministic fallback events')
                counts.append(events.pop())
            w.writerow([phase,m,workers,len(labels),*(f'{x/1e6:.6f}' for x in (median(wall),min(wall),max(wall))),
                        *(f'{median(int(r[k]) for r in rr)/1e6:.6f}' for k in ('process_wall_ns','process_cpu_ns')),
                        f"{max(int(r['peak_rss_bytes']) for r in rr)/2**20:.3f}",f"{len(labels)*1e9/median(wall):.2f}",
                        f"{rate:.5f}",f"{rate/workers:.5f}",
                        f'{mean(per)/1000:.3f}' if per else '',f'{pct95(per)/1000:.3f}' if per else '',*counts])
    direct={h:med_job['scalar','direct',1,h] for h in labels}
    residue={h:med_job['scalar','residue-128',1,h] for h in labels}
    tests=[('Rust_direct_over_residue',direct,residue),('classical_over_Rust_direct',reference,direct),
           ('classical_over_Rust_residue',reference,residue)]
    groups={'all':list(labels),'100_to_104':[h for h,r in labels.items() if int(r['bits'])>=100],
            **{s:[h for h,r in labels.items() if r['seed']==s] for s in ('106003','106019')}}
    with (out/'replication_paired.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow("population inputs ratio numerator_mean_us denominator_mean_us time_ratio bootstrap_low bootstrap_high denominator_faster".split())
        for population,hs in groups.items():
            for name,t1,t2 in tests:
                a=[t1[h] for h in hs];b=[t2[h] for h in hs]
                rng=random.Random(106019)
                samples=[]
                for _ in range(5000):
                    indices=rng.choices(range(len(hs)),k=len(hs))
                    samples.append(sum(a[i] for i in indices)/sum(b[i] for i in indices))
                samples.sort()
                w.writerow([population,len(hs),name,f'{mean(a)/1000:.3f}',f'{mean(b)/1000:.3f}',
                            f'{sum(a)/sum(b):.6f}',f'{samples[125]:.6f}',f'{samples[4874]:.6f}',
                            sum(x>y for x,y in zip(a,b))])
    print(len(raw),'Rust process runs;',sum(int(r['inputs']) for r in raw),'complete answers;',
          len(external),'external calls;',sum(int(r['flint_fallback']) for r in external),'external fallbacks')
    for m,t in [('direct',direct),('residue-128',residue)]:
        es=Counter()
        for r in details:
            if r['phase']=='scalar' and r['method']==m and r['rep']=='0':
                for stage in ('prefix','brent','trial'):
                    if r[stage]=='1':es[stage]+=1;print(m,stage,r['n_hex'],r['seed'],r['id'])
        print(m,dict(es))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('output',type=Path)
    aggregate(ap.parse_args().output)
