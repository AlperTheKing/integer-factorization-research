"""Audit matched factorization calls and summarize latency, CPU, coverage and block RSS."""
import argparse
import collections
import csv
import gzip
import math
from pathlib import Path
import random
from statistics import mean, median

HERE = Path(__file__).resolve().parent
CANDIDATE = 'main_quarter'
CONTROLS = {'main_stock','tifa_balanced','tifa_general','tifa_log','tifa_quarter','flint_qs'}
REFS = {1: CONTROLS | {'upstream','pari','msieve'}, 2: CONTROLS}
ARMS = {w:s | {'main_positive','main_log',CANDIDATE,'upstream'} for w,s in REFS.items()}
REPEATS = {0,1,2}


def read(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as stream:
        return list(csv.DictReader(stream,delimiter='\t'))


def write(path, rows):
    with path.open('w') as stream:
        out=csv.DictWriter(stream,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def rounded(x):
    return 'NA' if x is None else f'{x:.6f}'


def groupings(panel):
    groups=collections.defaultdict(list)
    for hn,r in panel.items():
        for seed in (r['seed'],'both'):
            for bits in (r['bits'],'all'):
                groups[seed,bits,r['group']].append(hn)
    return groups


def resampled_means(ids, panel, costs, arms, rounds, strata=None):
    # The same draws are used for every arm and every comparison in this stratum.
    strata=strata or (lambda n:(panel[n]['seed'],panel[n]['bits']))
    bins=collections.defaultdict(list)
    for j,n in enumerate(ids):
        bins[strata(n)].append(j)
    values=[[costs[arm,n] for n in ids] for arm in arms]
    rng=random.Random(961079)
    output={arm:[] for arm in arms}
    for _ in range(rounds):
        indices=[i for key in sorted(bins) for i in rng.choices(bins[key],k=len(bins[key]))]
        for arm,series in zip(arms,values):
            output[arm].append(sum(series[i] for i in indices)/len(ids))
    return output


def interval(a):
    vals=sorted(a)
    return vals[math.floor(0.025*len(vals))], vals[math.ceil(0.975*len(vals))-1]


def collect(directory):
    inputs=read(directory/'inputs.tsv')
    panel={r['n_hex']:r for r in inputs if r['group']!='warm'}
    assert len(panel)==sum(r['group']!='warm' for r in inputs)
    labels={r['n_hex']:r for r in inputs}
    seen={}
    failures=set()
    for r in read(directory/'calls.tsv.gz'):
        n=r['n_hex']
        label=panel[n]
        w,a,k=int(r['workers']),r['arm'],int(r['repeat'])
        assert a in ARMS[w] and k in REPEATS
        assert all(r[key]==label[key] for key in ('seed','bits','group','p_hex','q_hex'))
        assert int(r['p_hex'],16)*int(r['q_hex'],16)==int(n,16)
        assert r['p_status'] in ('1','2') and r['q_status'] in ('1','2')
        key=(w,a,n,k)
        v=(int(r['wall_ns']),int(r['cpu_ns']))
        assert key not in seen and v[0]>0 and v[1]>=0
        seen[key]=v
    for r in read(directory/'failures.tsv'):
        w,a,k=int(r['workers']),r['arm'],int(r['repeat'])
        assert a in ARMS[w] and k in REPEATS and r['bits']==labels[r['n_hex']]['bits']
        if int(r['warm']):
            assert labels[r['n_hex']]['group']=='warm'
            continue
        assert r['n_hex'] in panel
        key=w,a,r['n_hex'],k
        assert key not in failures and key not in seen
        failures.add(key)
    expected={(w,a,n,k) for w in (1,2) for a in ARMS[w] for n in panel for k in REPEATS}
    if set(seen)|failures!=expected:
        raise ValueError(f'measurement matrix incomplete: {len(expected-(set(seen)|failures))} missing outcomes')
    med={}
    for w in (1,2):
        for arm in ARMS[w]:
            for n in panel:
                records=[seen[w,arm,n,k] for k in sorted(REPEATS) if (w,arm,n,k) in seen]
                if len(records)==3:
                    med[w,arm,n]=tuple(median(r[j] for r in records)/1e6 for j in (0,1))
    return panel,seen,med


def comparisons(common, ids, panel, w, med, rounds):
    costs={(a,n):med[w,a,n][0] for a in ARMS[w] for n in ids if (w,a,n) in med}
    means={a:mean(costs[a,n] for n in ids) for a in ARMS[w] if all((a,n) in costs for n in ids)}
    plans=[('matched',CANDIDATE,{'main_stock'}),
           ('positive_moment_control',CANDIDATE,{'main_positive'}),
           ('signed_log_control',CANDIDATE,{'main_log'}),
           ('fastest_strict_fixed',CANDIDATE,REFS[w]),
           ('unmodified' if w==1 else 'unmodified_extra_coordinator',CANDIDATE,{'upstream'}),
           ('schedule_control','main_stock',{'upstream'}),
           ('positive_vs_matched','main_positive',{'main_stock'}),
           ('log_vs_matched','main_log',{'main_stock'})]
    if w==2:
        plans.append(('fastest_allowing_extra_coordinator',CANDIDATE,REFS[w]|{'upstream'}))
    used=set()
    for _, candidate, refs in plans:
        if candidate in means and set(means)&refs:
            used.add(candidate)
            used.update(set(means)&refs)
    samples=resampled_means(ids,panel,costs,sorted(used),rounds) if used else {}
    rows=[]
    for role, candidate, reference_pool in plans:
        eligible=sorted(set(means)&reference_pool)
        missing=','.join(sorted(reference_pool-set(eligible)))
        reference=min(eligible,key=lambda item:(means[item],item)) if eligible else None
        ratio=lo=hi=selection_lo=selection_hi=None
        if candidate in means and reference in means:
            ratio=means[reference]/means[candidate]
            lo,hi=interval([b/a for b,a in zip(samples[reference],samples[candidate])])
            if len(reference_pool)>1:
                choice=[min(v) for v in zip(*(samples[arm] for arm in eligible))]
                selection_lo,selection_hi=interval([b/a for b,a in zip(choice,samples[candidate])])
        rows.append(dict(**common,arm=candidate,comparison=role,reference=reference or 'NA',
                         n=len(ids),reference_arms_incomplete=missing,
                         reference_ms=rounded(means.get(reference)),candidate_ms=rounded(means.get(candidate)),
                         speed_ref_over_candidate=rounded(ratio),lo95=rounded(lo),hi95=rounded(hi),
                         time_candidate_over_ref=rounded(1/ratio if ratio else None),
                         bootstrap_reselect_lo95=rounded(selection_lo),bootstrap_reselect_hi95=rounded(selection_hi)))
    return rows


def resources(directory):
    groups=collections.defaultdict(list)
    for r in read(directory/'blocks.tsv'):
        w, arm, k = int(r['workers']),r['arm'],int(r['repeat'])
        assert arm in ARMS[w] and k in REPEATS and 0<=int(r['returned'])<=int(r['requested'])
        for bits in (r['bits'],'all'):
            groups[w,arm,bits].append(r)
    result=[]
    for (w,a,b),group in sorted(groups.items()):
        original=[r for r in group if not int(r['retry'])]
        rss=[int(r['peak_rss_bytes'])/(1024**2) for r in original]
        allrss=[int(r['peak_rss_bytes'])/(1024**2) for r in group]
        busy=[float(r['busy_pct']) for r in original if r['busy_pct'] != '']
        assert original
        result.append(dict(workers=w,arm=a,bits=b,original_blocks=len(original),retry_blocks=len(group)-len(original),
                           original_nonzero_status=sum(r['status']!='0' for r in original),
                           original_returned=sum(int(r['returned']) for r in original),
                           original_requested=sum(int(r['requested']) for r in original),
                           median_block_peak_mib=rounded(median(rss)),max_block_peak_mib=rounded(max(allrss)),
                           blocks_with_busy_sample=len(busy),
                           mean_original_busy_pct=rounded(mean(busy) if busy else None)))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dir',type=Path,default=HERE)
    parser.add_argument('--out',type=Path,help='defaults to the measurement directory')
    parser.add_argument('--bootstrap',type=int,default=1999)
    args=parser.parse_args()
    if args.bootstrap<40:
        parser.error('at least 40 bootstrap replicates are needed for percentile limits')
    directory=args.dir.resolve()
    dest=(args.out or directory).resolve()
    dest.mkdir(exist_ok=True,parents=True)
    panel,seen,med=collect(directory)
    results,ratios=[],[]
    for (seed,bits,kind), ids in sorted(groupings(panel).items()):
        for w in (1,2):
            common=dict(seed=seed,bits=bits,group=kind,workers=w)
            for a in sorted(ARMS[w]):
                complete=[med[w,a,n] for n in ids if (w,a,n) in med]
                calls=sum((w,a,n,k) in seen for n in ids for k in REPEATS)
                full=len(complete)==len(ids)
                wall,cpu=(mean(r[j] for r in complete) if full else None for j in (0,1))
                results.append(dict(**common,arm=a,expected=len(ids),complete=len(complete),
                    expected_calls=3*len(ids),valid_calls=calls,wall_ms=rounded(wall),cpu_ms=rounded(cpu),
                    ratio_process_cpu_to_wall=rounded(cpu/wall if full else None)))
            ratios.extend(comparisons(common,ids,panel,w,med,args.bootstrap))
    blocks=resources(directory)
    write(dest/'summary.tsv',results)
    write(dest/'ratios.tsv',ratios)
    write(dest/'resources.tsv',blocks)
    print(len(panel),'timed inputs,',len(seen),'verified calls,',len(results),'coverage rows,',
          len(ratios),'comparisons,',len(blocks),'resource rows')


if __name__=='__main__':
    main()
