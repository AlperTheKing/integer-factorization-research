"""Replay both input streams and audit every planned factorization, endpoint and RSS receipt."""
import argparse
from collections import Counter, defaultdict
import csv
import ctypes
import gzip
import hashlib
import json
from math import log
from pathlib import Path
import random
import sys

from moment_check import NativeScoreCheck
from panel import Cert, PARI, draw_candidate_prime

HERE=Path(__file__).resolve().parent
A4_SHA='53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae'
MAIN=('balanced0','balanced1','balanced3','general0','general3','stock','msiqs','flint','qsieve')
FOLLOW=('balanced0','balanced3','moment','msiqs','yama_siqs','yama_auto')


def read(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:
        return list(csv.DictReader(f,delimiter='\t'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(test, detail):
    if not test:
        raise ValueError(detail)


class Checks:
    def __init__(self,args):
        self.prover=Cert(args.pari)
        self.verdict=ctypes.CDLL(str(args.a4.resolve())).a4pair_verdict
        self.verdict.argtypes=[ctypes.c_uint64,ctypes.c_uint64]
        self.verdict.restype=ctypes.c_int
        self.labels={}
        self.status={}
        self.score=NativeScoreCheck()

    def prime(self,p):
        if p not in self.status:
            require(self.prover.prime(p),('invalid PARI prime label',p))
            require(p.bit_length()<=128,('factor outside verifier interface',p))
            raw=self.verdict(p>>64,p&((1<<64)-1))
            require(raw in (1,2),('A4 rejected certified prime',p,raw))
            self.status[p]=raw

    def draw(self,rng,bits,smaller,used):
        while True:
            p,q=sorted((draw_candidate_prime(smaller,rng),draw_candidate_prime(bits-smaller,rng)))
            n=p*q
            if p!=q and n.bit_length()==bits and n not in used and self.prover.prime(p) and self.prover.prime(q):
                used.add(n)
                return n,p,q

    def endpoint(self,r):
        n,p,q=(int(r[c],16) for c in ('n_hex','p_hex','q_hex'))
        require(1<p<q and p*q==n and n.bit_length()==int(r['bits']),('bad factorization',r))
        self.prime(p)
        self.prime(q)
        require(self.labels.setdefault(n,(p,q))==(p,q),('conflicting labels',r))
        return n,p,q

    def signed_scores(self,n,quarter):
        primes=self.score.primes
        chi=[pow(n%p,(p-1)//2,p) for p in primes]
        weights,two=(self.score.weights,self.score.two) if quarter else (self.score.logweights,self.score.logtwo)
        winners=[]
        for sign in (1,-1):
            best=None
            for mag in self.score.candidates:
                k=sign*mag
                score=two[n*k%8]-.5*log(mag)
                for c,x,(ram,split) in zip(self.score.chi[k],chi,weights):
                    if c==0: score+=ram
                    elif c==x: score+=split
                if best is None or score>best[1]: best=k,score
            winners.append(best)
        threshold=1.2080321333 if quarter else 1.12565524633589
        return winners[1][0] if winners[1][1]>winners[0][1]+threshold else winners[0][0]


def audit_generator(args,check,used,follow):
    prefix='moment-' if follow else ''
    seeds=(1176011,1176037) if follow else (1174019,1174057)
    widths=(132,160,192) if follow else (132,144,160,176,192)
    stop=64 if follow else 96
    inputs=read(args.data/(prefix+'inputs.tsv'))
    screened=read(args.data/(prefix+'screened.tsv.gz'))
    denom=read(args.data/('moment-frequency.tsv' if follow else 'prevalence.tsv'))
    groups=defaultdict(list)
    panel=defaultdict(list)
    for row in screened: groups[int(row['seed']),int(row['bits'])].append(row)
    for row in inputs: panel[int(row['seed']),int(row['bits']),row['group']].append(row)
    keyset={(s,w) for s in seeds for w in widths}
    require(set(groups)==keyset and len(denom)==len(keyset),('generator grid',prefix))
    freq={(int(r['seed']),int(r['bits'])):r for r in denom}
    require(set(freq)==keyset,('denominator grid',prefix))
    represented=[]
    before=len(used)
    checked_scores={}
    def verify_row(row,rng,bits,small):
        n,p,q=check.draw(rng,bits,small,used)
        require((n,p,q)==check.endpoint(row),('stream replay differs',row['n_hex']))
        expected=check.signed_scores(n,False)
        require(int(row['signed_k'])==expected,('log choice',row['n_hex'],expected))
        if follow:
            km=check.signed_scores(n,True)
            require(int(row['moment_k'])==km,('moment choice',row['n_hex'],km))
        checked_scores[n]=expected
    for seed in seeds:
        for bits in widths:
            if follow:
                u,extra,third=(8,6,0) if bits<192 else (4,4,0)
                salt=f'moment/disagreement/{seed}/{bits}'
            else:
                u,extra,third=(12,8,4) if bits<=160 else (4,4,2)
                salt=f'wider-sign/balanced/{seed}/{bits}'
            rng=random.Random(salt)
            pool=groups[seed,bits]
            require(stop<=len(pool)<=stop+(1000 if follow else 1500),('screen count',seed,bits))
            for i,row in enumerate(pool):
                require(int(row['index'])==i and row['group']==('background' if i<stop else 'screened'),
                        ('noncontiguous screen',seed,bits,i))
                verify_row(row,rng,bits,bits//2)
            def criterion(row):
                return (int(row['signed_k'])!=int(row['moment_k'])) if follow else int(row['signed_k'])<0
            chosen=[r for r in pool[stop:] if criterion(r)]
            require(len(chosen)==extra and pool[-1]==chosen[-1],('incorrect stopping point',seed,bits))
            d=freq[seed,bits]
            require((int(d['background']),int(d['screened']),int(d['selected']))==(stop,len(pool)-stop,extra),d)
            field='different_k' if follow else 'picked_negative'
            require(int(d[field])==sum(criterion(r) for r in pool[:stop]),('background rate',d))
            if follow:
                require(int(d['different_sign'])==sum(int(r['signed_k'])*int(r['moment_k'])<0 for r in pool[:stop]),d)
            for tag,expected in [('unconditional',pool[:u]),('disagreement' if follow else 'negative',chosen)]:
                actual=panel[seed,bits,tag]
                require(actual==[dict(row,group=tag) for row in expected],('selection differs',seed,bits,tag))
                represented.extend(actual)
            supplements=[('warm',bits//2,1)] if follow else [('third',bits//3,third),('warm',bits//2,1)]
            for tag,small,count in supplements:
                records=panel[seed,bits,tag]
                require([int(r['index']) for r in records]==list(range(count)),('supplement count',seed,bits,tag))
                rng=random.Random(f'{"moment" if follow else "wider-sign"}/{tag}/{seed}/{bits}')
                for r in records: verify_row(r,rng,bits,small)
                represented.extend(records)
    require(represented==inputs and len({r['n_hex'] for r in inputs})==len(inputs),('panel order/uniqueness',prefix))
    require(len(used)-before==len(checked_scores),('unexpected reuse across panels',prefix))
    return inputs,dict(seeds=seeds,widths=widths,screened=len(screened),background=len(keyset)*stop,
                       distinct_moduli=len(used)-before,panel=len(inputs),
                       groups=dict(Counter(r['group'] for r in inputs)),frequency_cells=len(denom),
                       verified_signed_choices=len(checked_scores)*(2 if follow else 1))


def measurements(args,check,panel,follow):
    prefix='moment-' if follow else ''
    widths=sorted({int(r['bits']) for r in panel})
    cases={r['n_hex']:r for r in panel if r['group']!='warm'}
    warm=defaultdict(list)
    for r in panel:
        if r['group']=='warm': warm[int(r['bits'])].append(r['n_hex'])
    inputs=read(args.data/(prefix+'calls.tsv.gz'))
    failures=read(args.data/(prefix+'failures.tsv'))
    blocks=read(args.data/(prefix+'blocks.tsv'))
    arms={w:(FOLLOW if follow else (MAIN+('pari',) if w==1 else MAIN)) for w in (1,2)}
    expected={(rep,bits,w,a) for rep in range(3) for bits in widths for w in arms for a in arms[w]}
    obs=defaultdict(set)
    misses=defaultdict(set)
    receipts=defaultdict(list)
    status=Counter()
    def key(row):
        k=(int(row['repeat']),int(row['bits']),int(row['workers']),row['arm'])
        require(k in expected,('unexpected block',k))
        return k
    for r in inputs:
        k=key(r)
        n=r['n_hex']
        require(n in cases and n not in obs[k],('duplicate/unexpected call',k,n))
        case=cases[n]
        require(all(case[c]==r[c] for c in ('seed','bits','group','p_hex','q_hex')),('incorrect output',k,n))
        _,p,q=check.endpoint(r)
        require((int(r['p_status']),int(r['q_status']))==(check.status[p],check.status[q]),('A4 mismatch',k,n))
        require(int(r['wall_ns'])>0 and int(r['cpu_ns'])>=0,('missing counters',k,n))
        obs[k].add(n)
        status[(r['p_status'],r['q_status'])]+=1
    for row in failures:
        k=key(row)
        n=row['n_hex']
        require(n not in misses[k] and n not in obs[k],('failure overlaps',k,n))
        wflag=int(row['warm'])
        require(wflag in (0,1) and (n==warm[k[1]][k[0]%2] if wflag else n in cases),('failure labels',k,n))
        misses[k].add(n)
    for r in blocks: receipts[key(r)].append(r)
    require(set(receipts)==expected,('missing/out-of-scope blocks',len(expected-set(receipts))))
    stats=defaultdict(Counter)
    retries=process_faults=0
    for k in expected:
        rep,bits,w,arm=k
        candidates={n for n,r in cases.items() if int(r['bits'])==bits}
        warm_id=warm[bits][rep%2]
        require(obs[k]|(misses[k]-{warm_id})==candidates,('unaccounted cells',k))
        require(misses[k]<=candidates|{warm_id},('off-width failures',k))
        block=receipts[k]
        primary=[r for r in block if int(r['retry'])==0]
        retry=[r for r in block if int(r['retry'])==1]
        require(len(primary)==1 and len(primary)+len(retry)==len(block),('invalid initial/retry receipts',k))
        require(int(primary[0]['requested'])==len(candidates)+1,('warm-inclusive size',k))
        require(len(retry)==int(primary[0]['requested'])-int(primary[0]['returned']),('missing retry records',k))
        require(all(int(r['requested'])==1 for r in retry),('non-singleton retry',k))
        require(all(0<=int(r['returned'])<=int(r['requested']) and int(r['peak_rss_bytes'])>0 for r in block),('invalid RSS or totals',k))
        require(sum(int(r['returned']) for r in block)==len(obs[k])+int(warm_id not in misses[k]),('receipts vs output rows',k))
        s=stats[f'{arm}/cap{w}']
        s.update(dict(expected=len(candidates),succeeded=len(obs[k]),failed=len(misses[k]-{warm_id}),
                      warm_expected=1,warm_failed=int(warm_id in misses[k]),rss_receipts=len(block)))
        retries+=len(retry)
        process_faults+=sum(r['status']!='0' for r in block)
    pins=json.loads((args.data/(prefix+'measurement-pins.json')).read_text())
    require(any(Path(p).name==args.a4.name and v==A4_SHA for p,v in pins.items()),'unpinned A4')
    return dict(calls=len(inputs),failure_records=len(failures),failures=failures,
                primary_blocks=len(expected),retry_blocks=retries,nonzero_child_statuses=process_faults,
                children_with_peak_rss=len(blocks),endpoints_by_status={','.join(s):v for s,v in status.items()},
                by_service=dict(sorted(stats.items())),pin_records=len(pins))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--data',type=Path,default=HERE)
    ap.add_argument('--phase',choices=['labels','main','followup','all'],default='all')
    ap.add_argument('--pari',type=Path,default=PARI)
    ap.add_argument('--a4',type=Path,default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    require(sha(args.a4)==A4_SHA,'different A4 release')
    check=Checks(args)
    used=set()
    report={'a4_sha256':A4_SHA}
    try:
        for follow in (False,True):
            panels,labels=audit_generator(args,check,used,follow)
            data={'labels':labels}
            if args.phase=='all' or (args.phase=='followup' if follow else args.phase=='main'):
                data['measurements']=measurements(args,check,panels,follow)
            report['followup' if follow else 'main']=data
        report['distinct_moduli']=len(used)
        report['distinct_pari_proven_factors']=len(check.status)
        report['raw_a4_factor_status']=dict(Counter(check.status.values()))
    finally:
        check.prover.close()
    blob=json.dumps(report,indent=2,sort_keys=True)+'\n'
    if args.output: args.output.write_text(blob)
    else: print(blob,end='')


if __name__=='__main__':
    main()
