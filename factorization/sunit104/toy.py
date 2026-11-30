"""Check the native lattice solver separately from fallback on 24 small balanced semiprimes."""
import argparse
import csv
import io
from math import isqrt
from pathlib import Path
from random import Random
import subprocess

SEED=156419
WIDTHS=(16,20,24,28,32,36)
ARMS=('ordinary','forced')


def is_prime(n):
    return n>=2 and all(n%v for v in range(2,isqrt(n)+1))


def panel():
    rng=Random(SEED)
    records=[]
    for bits in WIDTHS:
        b=bits//2
        low=max(129,1<<(b-1))|1
        primes=[p for p in range(low,1<<b,2) if is_prime(p)]
        seen=set()
        while len(seen)<4:
            p,q=sorted(rng.sample(primes,2))
            n=p*q
            if n.bit_length()!=bits or n in seen:
                continue
            seen.add(n)
            records.append((bits,len(seen),n,p,q))
    return records


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('binary',type=Path)
    args.add_argument('output',type=Path)
    a=args.parse_args()
    labels=panel()
    payload=''.join(f'{n:x}\n' for _,_,n,_,_ in labels)
    results=[]
    for arm in ARMS:
        run=subprocess.run([a.binary.resolve(),arm],input=payload,text=True,
                           capture_output=True,check=True,timeout=60)
        assert not run.stderr
        rows=csv.DictReader(io.StringIO(run.stdout),delimiter='\t')
        for r,(bits,i,n,p,q) in zip(rows,labels,strict=True):
            assert r['arm']==arm and int(r['n_hex'],16)==n and int(r['bits'])==bits
            assert int(r['p_hex'],16)==p and int(r['q_hex'],16)==q
            assert 127<p<q and p*q==n and p.bit_length()==q.bit_length()==bits//2
            assert is_prime(p) and is_prime(q)
            tried,smooth,rank,deps,minimum,native=map(int,(r[k] for k in
                     ('tried','smooth','rank','dependencies','min_cofactor_bits','native')))
            assert 0<tried<=4*289 and 0<=smooth<=tried and 0<=rank<=32 and smooth==rank+deps
            assert native in (0,1) and (not native or deps>0)
            assert (smooth==0 or minimum==1) and minimum>0
            # Each service returns the certified factors, including when TIFA found them.
            # Only a reported native split with a genuine dependency counts for the lattice.
            lattice_factor=f'{p:x}' if native else '-'
            results.append([SEED,bits,i,f'{n:x}',f'{p:x}',f'{q:x}',arm,tried,smooth,rank,deps,
                            minimum,native,1-native,lattice_factor])
    with a.output.open('x') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('seed bits id n_hex p_hex q_hex arm tried smooth rank dependencies min_cofactor_bits native_split reference_fallback lattice_factor_hex'.split())
        w.writerows(results)
    for bits in WIDTHS:
        print(bits,*(sum(r[-3] for r in results if r[1]==bits and r[6]==arm) for arm in ARMS))
    for arm in ARMS:
        rs=[r for r in results if r[6]==arm]
        print(arm,'native',sum(r[-3] for r in rs),'fallback',sum(r[-2] for r in rs),
              'tried',sum(r[7] for r in rs),'smooth',sum(r[8] for r in rs),'dependencies',sum(r[10] for r in rs))
        first=next((r for r in rs if r[-3]),None)
        if first:
            print('split',int(first[3],16),int(first[4],16),int(first[5],16),'after',first[7],'candidates')


if __name__=='__main__':main()
