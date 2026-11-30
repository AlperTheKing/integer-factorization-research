"""Replay route selections and validate full call/RSS coverage with paired input intervals."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
from statistics import mean, median
from archive_check import A4_SHA, Checks, require
from route_study import A4, ARMS, GROUPS, HERE, PARI, SEEDS, read, save, sha
from report import paired


def generation(args,checks):
    root=args.data
    screened=read(root/'route_screened.tsv.gz')
    panel=read(root/'route_inputs.tsv')
    freq={int(r['seed']):r for r in read(root/'route_frequency.tsv')}
    seen={int(r['n_hex'],16) for name in ('inputs.tsv','screened.tsv.gz','moment-inputs.tsv','moment-screened.tsv.gz')
          for r in read(HERE/name)}
    before=len(seen)
    regenerated=[]
    for seed in SEEDS:
        stream=[r for r in screened if int(r['seed'])==seed]
        require(len(stream)<=1564 and len(stream)>64,'wrong screening length')
        balanced=random.Random(f'route192/balanced/{seed}')
        def replay(r,rng,small):
            n,p,q=checks.draw(rng,192,small,seen)
            require((n,p,q)==checks.endpoint(r),('label',seed,r))
            require(int(r['signed_k'])==checks.signed_scores(n,False),('score',r['n_hex']))
        for i,r in enumerate(stream):
            require(int(r['index'])==i and r['group']==('background' if i<64 else 'screened'),r)
            replay(r,balanced,96)
        neg=[r for r in stream[64:] if int(r['signed_k'])<0]
        require(len(neg)==6 and neg[-1]==stream[-1],('stopping',seed))
        f=freq[seed]
        require([int(f[c]) for c in ('bits','background','picked_negative','screened','selected')]==
                [192,64,sum(int(r['signed_k'])<0 for r in stream[:64]),len(stream)-64,6],f)
        regenerated.extend(dict(r,group='unconditional') for r in stream[:12])
        regenerated.extend(dict(r,group='negative') for r in neg)
        for group,small,count in [('third',64,4),('warm',96,1)]:
            rng=random.Random(f'route192/{group}/{seed}')
            vals=[r for r in panel if int(r['seed'])==seed and r['group']==group]
            require([int(r['index']) for r in vals]==list(range(count)),group)
            for r in vals: replay(r,rng,small)
            regenerated.extend(vals)
    require(panel==regenerated and set(freq)==set(SEEDS) and len(screened)==sum(int(r['screened'])+64 for r in freq.values()),
            'selection does not match panel')
    return panel,dict(distinct_generated=len(seen)-before,screened=len(screened),frequencies=list(freq.values()),
                      groups=dict(Counter(r['group'] for r in panel)))


def analyze(args,checks,panel):
    folder=args.data
    labels={r['n_hex']:r for r in panel if r['group']!='warm'}
    warm={int(r['seed']):r['n_hex'] for r in panel if r['group']=='warm'}
    raw=read(folder/'route_calls.tsv.gz')
    failures=read(folder/'route_failures.tsv')
    receipts=read(folder/'route_blocks.tsv')
    keys={(rep,w,arm) for rep in range(3) for w in (1,2) for arm in ARMS}
    times=defaultdict(dict)
    rss=defaultdict(list)
    missed=defaultdict(set)
    hits=defaultdict(set)
    blocks=defaultdict(list)
    def key(r):
        k=(int(r['repeat']),int(r['workers']),r['arm'])
        require(k in keys and int(r['bits'])==192,k)
        return k
    for r in raw:
        k=key(r)
        rep,w,arm=k
        n=r['n_hex']
        require(n in labels and n not in hits[k],('duplicate/unexpected',k,n))
        hits[k].add(n)
        label=labels[n]
        require(all(r[c]==label[c] for c in ('bits','seed','group','p_hex','q_hex')),r)
        _,p,q=checks.endpoint(r)
        require((int(r['p_status']),int(r['q_status']))==(checks.status[p],checks.status[q]),r)
        times[w,arm,n][rep]=int(r['wall_ns'])/1000
    for r in failures:
        k=key(r)
        n=r['n_hex']
        require(n not in hits[k] and n not in missed[k],('duplicate failure',k,n))
        require((n==warm[SEEDS[k[0]%2]]) if int(r['warm']) else n in labels,r)
        missed[k].add(n)
    for r in receipts:
        k=key(r)
        require(int(r['peak_rss_bytes'])>0 and 0<=int(r['returned'])<=int(r['requested']),r)
        blocks[k].append(r)
        rss[k[1],k[2]].append(int(r['peak_rss_bytes']))
    require(set(blocks)==keys,'missing RSS block')
    for k in keys:
        n_warm=warm[SEEDS[k[0]%2]]
        require(hits[k]==set(labels)-(missed[k]-{n_warm}),('unaccounted inputs',k))
        primary=[r for r in blocks[k] if r['retry']=='0']
        retry=[r for r in blocks[k] if r['retry']=='1']
        require(len(primary)==1 and int(primary[0]['requested'])==len(labels)+1,k)
        require(len(retry)==len(labels)+1-int(primary[0]['returned']) and all(int(r['requested'])==1 for r in retry),k)
        require(sum(int(r['returned']) for r in blocks[k])==len(hits[k])+int(n_warm not in missed[k]),k)
    provider_build=json.loads(args.provider_pins.read_text())
    direct_pins=json.loads((folder/'route_pins.json').read_text())
    transitive={}
    for key,path in provider_build['defaults'].items():
        value=sha(Path(path))
        require(value==provider_build['sha256'][path],('mounted dependency changed',key,path))
        if key!='WIDE_ROUTE_DEFAULT_SELECTOR': require(value==direct_pins[path],('study pin',key))
        transitive[key]=value
    route_image=str(args.provider_pins.parent/'retained.dylib')
    require(provider_build['sha256'][route_image]==direct_pins[route_image]==sha(Path(route_image)),
            'dispatch shared library mismatch')
    coverage=[]
    for w in (1,2):
        for arm in ARMS:
            vs=rss[w,arm]
            coverage.append(dict(workers=w,arm=arm,planned=len(labels)*3,
                       completed=sum(len(hits[rep,w,arm]) for rep in range(3)),rss_blocks=len(vs),
                       median_block_rss_bytes=median(vs),max_block_rss_bytes=max(vs)))
    stats=[]
    for group in GROUPS:
        for seed in ('both',*map(str,SEEDS)):
            ns=sorted(n for n,r in labels.items() if r['group']==group and seed in ('both',r['seed']))
            strata={n:labels[n]['seed'] for n in ns}
            for w in (1,2):
                values={(arm,n):median(times[w,arm,n].values()) for arm in ARMS for n in ns if set(times[w,arm,n])=={0,1,2}}
                good=[a for a in ARMS if all((a,n) in values for n in ns)]
                if 'route' not in good: continue
                controls=[a for a in good if a!='route']
                if not controls: continue
                best=min(controls,key=lambda a:sum(values[a,n] for n in ns))
                for role,ordinary in [('fastest_fixed',best),('previous_signed','balanced3')]:
                    if ordinary not in good: continue
                    point,lo,hi=paired(ns,strata,values,ordinary,'route')
                    stats.append(dict(group=group,seed=seed,workers=w,comparison=role,control=ordinary,
                                      cases=len(ns),route_us=f'{mean(values["route",n] for n in ns):.3f}',
                                      control_us=f'{mean(values[ordinary,n] for n in ns):.3f}',
                                      control_over_route=f'{point:.5f}',lo95=f'{lo:.5f}',hi95=f'{hi:.5f}'))
    save(folder/'route_ratios.tsv',list(stats[0]),stats)
    save(folder/'route_coverage.tsv',list(coverage[0]),coverage)
    return dict(calls=len(raw),failure_records=failures,children=len(receipts),
                nonzero_children=sum(r['status']!='0' for r in receipts),rss_covered=len(receipts),
                case_count=len(labels),coverage=coverage,mounted_dependencies=transitive,status_pairs=dict(Counter(r['p_status']+','+r['q_status'] for r in raw)))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--data',type=Path,default=HERE)
    ap.add_argument('--pari',type=Path,default=PARI)
    ap.add_argument('--a4',type=Path,default=A4)
    ap.add_argument('--provider-pins',type=Path,default=Path('/private/tmp/qs-widersign-route/route-build.json'))
    ap.add_argument('--labels-only',action='store_true')
    ap.add_argument('--output',type=Path)
    a=ap.parse_args()
    require(sha(a.a4)==A4_SHA,'wrong A4')
    checks=Checks(a)
    try:
        panel,info=generation(a,checks)
        if not a.labels_only: info['measurement']=analyze(a,checks,panel)
        info.update(a4_sha256=A4_SHA,distinct_prime_labels=len(checks.status),
                    label_a4_status=dict(Counter(checks.status.values())))
    finally:
        checks.prover.close()
    report=json.dumps(info,indent=2)+'\n'
    if a.output: a.output.write_text(report)
    else: print(report,end='')


if __name__=='__main__':
    main()
