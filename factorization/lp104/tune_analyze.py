"""Verify archived paired runs and report full-factorization times per width."""
import argparse
import csv
import random
from collections import Counter, defaultdict
from statistics import mean, median

METHODS = ('stock','base7of8','length3of4','base-length','accept-plus1','base-length-plus1')


def report(raw, inputs, confirm=False):
    seeds=(104543,) if confirm else (104513,104519)
    methods=('stock','mpqs3-base-length') if confirm else METHODS
    output_seeds=seeds if confirm else (*seeds,'pooled')
    fixtures = {}
    with open(inputs) as f:
        for row in csv.reader(f, delimiter='\t'):
            seed, i, bits = map(int,row[:3])
            n,p,q = (int(x,16) for x in row[3:])
            if p*q != n or p >= q or n.bit_length() != bits or (seed,i) in fixtures:
                raise ValueError('bad fixture')
            fixtures[seed,i] = (bits,n,p,q)
    widths = Counter((seed,v[0]) for (seed,_),v in fixtures.items())
    if widths != Counter({(seed,b):4 for seed in seeds for b in range(72,105)}):
        raise ValueError('wrong stratification')
    if len({v[1] for v in fixtures.values()}) != len(fixtures):
        raise ValueError('duplicated input')
    all_samples = defaultdict(dict)
    with open(raw) as f:
        rows = csv.DictReader((line for line in f if not line.startswith('#')),delimiter='\t')
        for r in rows:
            k = int(r['seed']),int(r['id'])
            m = r['method']
            observed = (int(r['bits']), *(int(r[f],16) for f in ('n_hex','p_hex','q_hex')))
            if m not in methods or m in all_samples[k] or fixtures[k] != observed:
                raise ValueError('unexpected row')
            samples = [list(map(int,r[c].split(','))) for c in ('wall_ns','cpu_ns')]
            if any(len(xs)!=6 or min(xs)<=0 for xs in samples):
                raise ValueError('invalid measurement')
            fb, warm, status = (int(r[f]) for f in ('fallback_calls','warm_fallback','kernel_status'))
            if warm not in (0,1) or fb != 6*warm or status<2 and not warm:
                raise ValueError('inconsistent fallback accounting')
            all_samples[k][m] = (*[median(xs)/1000 for xs in samples],fb,warm)
    if set(all_samples) != set(fixtures) or any(set(ms)!=set(methods) for ms in all_samples.values()):
        raise ValueError('incomplete method panel')
    print(f'# Verified {len(fixtures)} distinct inputs, two certified factors each, '
          f'{len(fixtures)*len(methods)*6} timed calls and {len(fixtures)*len(methods)} warmups.')
    print('# Mean of per-input six-sample medians. Ratio uses stock wall time / method wall time.')
    print('seed','width','n','method','wall_us','cpu_us','stock/wall','faster_inputs','timed_fallback_calls',sep='\t')
    for seed in output_seeds:
        for lo,hi in [(72,80),(81,88),(89,96),(97,104),(72,104)]:
            keys = [k for k,v in fixtures.items() if (seed=='pooled' or k[0]==seed) and lo<=v[0]<=hi]
            stock = [all_samples[k]['stock'][0] for k in keys]
            for m in methods:
                data = [all_samples[k][m] for k in keys]
                w,c,fb,_ = zip(*data)
                print(seed,f'{lo}-{hi}',len(keys),m,f'{mean(w):.3f}',f'{mean(c):.3f}',
                      f'{sum(stock)/sum(w):.4f}',sum(b<a for a,b in zip(stock,w)),sum(fb),sep='\t')
    if not confirm:
        print('# Post-hoc wall-time diagnostics. The dispatch uses stock up to 96 bits and base-length above 96.')
        print('# The oracle takes the fastest six-sample median on each input with free knowledge of all timings.')
        print('seed','stock_us','dispatch_us','stock/dispatch','oracle_us','stock/oracle',sep='\t')
        for seed in output_seeds:
            keys = [k for k in fixtures if seed == 'pooled' or k[0]==seed]
            baseline = mean(all_samples[k]['stock'][0] for k in keys)
            dispatch = mean(all_samples[k]['base-length' if fixtures[k][0]>96 else 'stock'][0] for k in keys)
            oracle = mean(min(v[0] for v in all_samples[k].values()) for k in keys)
            print(seed,f'{baseline:.3f}',f'{dispatch:.3f}',f'{baseline/dispatch:.4f}',
                  f'{oracle:.3f}',f'{baseline/oracle:.4f}',sep='\t')
    print('# Descriptive paired bootstrap for the wall ratio, stratified by seed and exact width.')
    print('# Two-sided percentile interval, 2000 deterministic resamplings, no correction for multiple methods.')
    print('seed','width','method','low_2.5pct','high_97.5pct',sep='\t')
    windows=(72,97) if confirm else (72,)
    for seed,lo in ((s,w) for s in output_seeds for w in windows):
        groups = defaultdict(list)
        for k, (width,*_) in fixtures.items():
            if width>=lo and (seed=='pooled' or k[0]==seed):
                groups[k[0],width].append(k)
        rng = random.Random(513519)
        ratios = defaultdict(list)
        for _ in range(2000):
            keys = [rng.choice(ks) for ks in groups.values() for _ in ks]
            elapsed = [sum(all_samples[k][m][0] for k in keys) for m in methods]
            for m,t in zip(methods[1:],elapsed[1:]):
                ratios[m].append(elapsed[0]/t)
        for m in methods[1:]:
            xs=sorted(ratios[m])
            print(seed,f'{lo}-104',m,f'{xs[49]:.4f}',f'{xs[1949]:.4f}',sep='\t')


if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('raw')
    ap.add_argument('input')
    ap.add_argument('--confirm',action='store_true')
    args=ap.parse_args()
    report(args.raw,args.input,args.confirm)
