"""Compute relation yield and whole-period upper bounds on omitted prime-power credit."""
import csv
import gzip
from math import isqrt, log
from profile import HERE, save
import re

def main():
    calls=list(csv.DictReader((HERE/'profile_calls.tsv').open(),delimiter='\t'))
    lookup={(r['mode'],int(r['workers']),r['n']):r for r in calls}
    extra={}
    for line in gzip.open(HERE/'profile_raw.txt.gz','rt'):
        match=re.match(r'(stock|quarter) workers (\d+)',line)
        if match:mode,cap=match[1],int(match[2])
        if line.startswith('BEGIN '):
            n=line.split()[1]; extra[mode,cap,n]={}
        match=re.search(r'pmin (\d+), pmax (\d+)',line)
        if match: extra[mode,cap,n].update(pmin=int(match[1]),pmax=int(match[2]))
        match=re.search(r'accepted (\d+) smooth, (\d+) one-LP',line)
        if match: extra[mode,cap,n].update(smooth=int(match[1]),one_lp=int(match[2]))
    high=max(r['pmax'] for r in extra.values())
    sieve=bytearray([1])*(high+1);sieve[:2]=b'\0\0'
    for x in range(2,isqrt(high)+1):
        if sieve[x]: sieve[x*x::x]=bytes((high-x*x)//x+1)
    primes=[p for p,c in enumerate(sieve) if c]
    rows=[]
    for key,r in extra.items():
        c=lookup[key]
        # Upper-bound all odd simple roots by two, and every admissible
        # factor base by *all* primes in the observed min/max interval.
        valid=[p for p in primes if r['pmin']<=p<=r['pmax']]
        weight=2*sum(log(p)/(p*(p-1)) for p in valid)
        second=2*sum(1/p**2 for p in valid)
        rows.append(dict(mode=key[0],workers=key[1],bits=c['bits'],n=key[2],**r,
                    polynomials=c['polys'],initial=c['initial'],filtered=c['filtered'],
                    whole_period_p2_touches_upper=f'{second:.7g}',extra_log_upper=f'{weight:.7g}'))
    save(HERE/'profile_relations.tsv',rows)
    for bits in ('144','168','192'):
        z=[r for r in rows if r['mode']=='quarter' and r['workers']==1 and r['bits']==bits]
        total=lambda k:sum(int(r[k]) for r in z)
        accepted=total('smooth')+total('one_lp')
        print(bits,total('smooth'),total('one_lp'),round(accepted/total('polynomials'),3),
              f'{100*accepted/total("filtered"):.2f}',
              [round(100*float(r['whole_period_p2_touches_upper']),3) for r in z])
if __name__=='__main__': main()
