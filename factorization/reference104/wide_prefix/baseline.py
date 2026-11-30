"""Compare existing complete campaigns and exact bounded-group probe coverage on their labeled inputs."""
import collections
import csv
from fractions import Fraction
import gzip
from math import gcd, isqrt, lcm
from pathlib import Path
from random import Random
from statistics import mean, median

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'mainline_moment'
B1,B2=315,15750
PRIMES=[p for p in range(2,B2+1) if all(p%d for d in range(2,isqrt(p)+1))]
STAGE2=[p for p in PRIMES if p>B1]
E=lcm(*range(1,B1+1))


def read(name):
    path=SOURCE/name
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:
        return list(csv.DictReader(f,delimiter='\t'))


def save(name, rows):
    with (HERE/name).open('w') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def f(v):
    return 'NA' if v is None else f'{v:.6f}'


def ledgers(labels):
    rv=[]
    for filename in ('calls.tsv.gz','rust-calls.tsv.gz'):
        buckets=collections.defaultdict(dict)
        for r in read(filename):
            n,a,w=r['n_hex'],r['arm'],int(r['workers'])
            p,q=(int(r[k],16) for k in ('p_hex','q_hex'))
            assert p*q==int(n,16) and r['p_status'] in ('1','2') and r['q_status'] in ('1','2')
            assert all(r[k]==labels[n][k] for k in ('bits','group','seed','p_hex','q_hex'))
            records=buckets[w,a,n]
            rep=int(r['repeat'])
            assert rep not in records
            records[rep]=int(r['wall_ns'])/1e6
        assert all(set(vals)=={0,1,2} for vals in buckets.values())
        rv.append({k:median(vals.values()) for k,vals in buckets.items()})
    return tuple(rv)


def jacobi(a,n):
    x=1
    a%=n
    while a:
        while not a%2:
            a//=2
            if n%8 in (3,5): x=-x
        if a%4==n%4==3: x=-x
        a,n=n%a,a
    return x if n==1 else 0


def trace(a,e,p):
    v,w=2,a
    for b in bin(e)[2:]:
        m=(v*w-a)%p
        if b=='0':
            v,w=(v*v-2)%p,m
        else:
            v,w=m,(w*w-2)%p
    return v


def stage(m,g,plus):
    # A labeled oracle checks which eligible residual orders can occur.
    # The actual stage-1/prime endpoint depends only on the modulus and chosen base.
    order=m-jacobi(g*g-4,m) if plus else m-1
    image_order=order//gcd(order,E)
    candidates=[ell for ell in STAGE2 if image_order%ell==0]
    profile={1: Fraction(1,image_order)}
    profile.update({ell:Fraction(ell-1,image_order) for ell in candidates})
    profile[0]=1-sum(profile.values())
    value=trace(g,E,m) if plus else pow(g,E,m)
    identity=2 if plus else 1
    if value==identity:
        return 1, profile
    for ell in candidates:
        tail=trace(value,ell,m) if plus else pow(value,ell,m)
        if tail==identity:
            return ell,profile
    return 0, profile


def difference(p,q):
    # One gcd per endpoint can split if the first local capture times differ.
    return p!=q


def probe(row):
    n,p,q=(int(row[k],16) for k in ('n_hex','p_hex','q_hex'))
    traces=[t for t in range(3,19) if jacobi(t*t-4,n)==-1]
    result={}
    for name,t,plus in [('pm',2,False),('lucas3',3,True),
                        ('jac',traces[0] if traces else 0,True)]:
        if t:
            assert gcd(t*t-4,n)==1 if plus else gcd(t,n)==1
            ep1,h1=stage(p,t,plus)
            ep2,h2=stage(q,t,plus)
            upper=1-h1[0]*h2[0]
            split=1-sum(mass*h2.get(code,0) for code,mass in h1.items())
            # Independently verify every reported divisor using the original
            # modulus only, never providing a label to the endpoint arithmetic.
            hit=int(bool(difference(ep1,ep2)))
            if hit:
                first=min(v for v in (ep1,ep2) if v)
                z=trace(t,first*E,n) if plus else pow(t,first*E,n)
                assert gcd(z-(2 if plus else 1),n) in (p,q)
        else:
            ep1=ep2=hit=0
            upper=split=0
        result.update({name+'_trace':t, name+'_p_endpoint':ep1, name+'_q_endpoint':ep2,
                       name+'_hit':hit,name+'_uniform_upper':float(upper),
                       name+'_uniform_split':float(split)})
    return result


def groups(panel):
    g=collections.defaultdict(list)
    for n,r in panel.items():
        for s in (r['seed'],'both'):
            for b in (r['bits'],'all'):
                g[s,b,r['group']].append(n)
    return g


def paired(ids,labels,vals,a,b):
    rat=sum(vals[a,n] for n in ids)/sum(vals[b,n] for n in ids)
    bins=collections.defaultdict(list)
    for n in ids:
        r=labels[n]
        bins[r['bits'],r['seed']].append((vals[a,n],vals[b,n]))
    rng=Random(1183319)
    boot=[]
    for _ in range(999):
        draw=[v for key in sorted(bins) for v in rng.choices(bins[key],k=len(bins[key]))]
        boot.append(sum(x for x,_ in draw)/sum(y for _,y in draw))
    boot.sort()
    return rat,boot[24],boot[974]


def main():
    labels={r['n_hex']:r for r in read('inputs.tsv') if r['group']!='warm'}
    first,second=ledgers(labels)
    coverage={n:probe(r) for n,r in labels.items()}
    summary,budgets,details,mixtures=[],[],[],[]
    for n,r in labels.items():
        for w in (1,2):
            details.append(dict(seed=r['seed'],bits=r['bits'],group=r['group'],n_hex=n,workers=w,
                     general_ms=f(first[w,'tifa_general',n]),main1_ms=f(first[w,'main_quarter',n]),
                     tifa1_ms=f(first[w,'tifa_quarter',n]),main2_ms=f(second[w,'main_quarter',n]),
                     tifa2_ms=f(second[w,'tifa_quarter',n]),rust2_ms=f(second[w,'rust_quarter',n]),
                     **coverage[n]))
    for w in (1,2):
        values={(a,n):ms for (workers,a,n),ms in first.items() if workers==w}
        values.update({(a+'2',n):ms for (workers,a,n),ms in second.items() if workers==w})
        for (seed,bits,kind),ids in sorted(groups(labels).items()):
            common=dict(seed=seed,bits=bits,group=kind,workers=w,n=len(ids))
            pairs=[('primary','tifa_general','main_quarter'),('primary','tifa_general','tifa_quarter'),
                   ('repeat_same_moduli','main_quarter2','main_quarter'),
                   ('repeat_same_moduli','tifa_quarter2','tifa_quarter'),
                   ('rust_campaign','rust_quarter2','main_quarter2')]
            for phase,a,b in pairs:
                xs=[values[a,n] for n in ids]; ys=[values[b,n] for n in ids]
                ratio,lo,hi=paired(ids,labels,values,a,b)
                rels=sorted(x/y for x,y in zip(xs,ys))
                gain=[max(0,y-x) for x,y in zip(xs,ys)]
                oracle=mean(min(x,y) for x,y in zip(xs,ys))
                summary.append(dict(**common,campaign=phase,numerator=a,denominator=b,
                            mean_a_ms=f(mean(xs)),mean_b_ms=f(mean(ys)),ratio=f(ratio),lo95=f(lo),hi95=f(hi),
                            a_faster=sum(x<y for x,y in zip(xs,ys)),median_input_ratio=f(median(rels)),
                            min_input_ratio=f(rels[0]),max_input_ratio=f(rels[-1]),
                            mean_oracle_min_ms=f(oracle),best_fixed_over_oracle=f(min(mean(xs),mean(ys))/oracle),
                            top_one_share_of_a_gains=f(max(gain)/sum(gain) if sum(gain) else None)))
            for variant in ('pm','lucas3','jac','pm_then_lucas3','pm_then_jac'):
                extra=variant.split('_then_')[-1]
                chained='then' in variant
                reaching=[n for n in ids if not chained or not coverage[n]['pm_hit']]
                hits=[n for n in reaching if coverage[n][extra+'_hit']]
                for phase,arm in [('primary','main_quarter'),('rust_campaign','rust_quarter2')]:
                    # Nonnegative product/A4 costs omitted give a necessary clock allowance.
                    avoided=sum(values[arm,n] for n in hits)
                    budgets.append(dict(**common,campaign=phase,terminal=arm,probe=variant,reached=len(reaching),
                        new_hits=len(hits),gross_saved_ms=f(avoided),
                        upper_ms_per_reached=f(avoided/len(reaching) if reaching else None),
                        upper_ms_per_original=f(avoided/len(ids)),
                        uniform_hit_upper_per_reached=f"{mean(coverage[n][extra+'_uniform_upper'] for n in reaching):.8g}" if reaching else '',
                        uniform_split_per_reached=f"{mean(coverage[n][extra+'_uniform_split'] for n in reaching):.8g}" if reaching else ''))
        for seed in sorted({r['seed'] for r in labels.values()}|{'both'}):
            for bits in sorted({r['bits'] for r in labels.values()}|{'all'}):
                xs={}
                for kind in ('unconditional','third'):
                    ids=groups(labels)[seed,bits,kind]
                    xs[kind]=mean(values['tifa_general',n]-values['main_quarter',n] for n in ids)
                db,da=xs['unconditional'],xs['third']
                threshold=db/(db-da) if db!=da else None
                mixtures.append(dict(seed=seed,bits=bits,workers=w,
                    general_minus_signed_balanced_ms=f(db),general_minus_signed_asym_ms=f(da),
                    asym_fraction_break_even=f(threshold if threshold is not None and 0<=threshold<=1 else None)))
    save('baseline_inputs.tsv',details);save('baseline_summary.tsv',summary)
    save('baseline_budgets.tsv',budgets);save('baseline_mixture.tsv',mixtures)
    print(len(labels),'inputs',len(summary),'paired cells',len(budgets),'probe cells')


if __name__=='__main__':
    main()
