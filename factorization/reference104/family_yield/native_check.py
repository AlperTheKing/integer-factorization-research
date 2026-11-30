"""Check fixed-family geometry, real Gray roots, complete split, and relation counts on independent fixtures."""
import csv
import gzip
import json
import math
import os
from pathlib import Path
import subprocess

from family_build import BASE,HERE,OUT,Q_VALUES,sha

A4=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib')
RUNNER=Path('/private/tmp/qs-early-square-runner/runner')
FIX=HERE.parent/'early_square/native-fixtures.tsv'


def release(mount,cap,rows):
    env=dict(os.environ,PAIRPROOF_REFERENCES=str(mount),A4PAIR_LIB=str(A4))
    proc=subprocess.run([RUNNER,f'retained{cap}'],env=env,text=True,capture_output=True,
                        input=''.join(r['n_hex']+'\n' for r in rows),check=True,timeout=120)
    got=proc.stdout.strip().splitlines()
    assert len(got)==len(rows)
    for r,line in zip(rows,got):
        mode,n,p,q,_,_,s,t,_,_=line.split()
        assert mode==f'retained{cap}' and (n,p,q)==tuple(r[k+'_hex'] for k in 'npq') and s==t=='2'


def inspect(mount,q,cap,r):
    n=int(r['n_hex'],16)
    proc=subprocess.run([mount/'native_probe',str(cap),A4],text=True,input=r['n_hex']+'\n',
                        capture_output=True,check=True,timeout=60)
    end,=[line.split()[1:] for line in proc.stdout.splitlines() if line.startswith('END ')]
    assert tuple(end)==(r['p_hex'],r['q_hex'],'2','2')
    families={}
    residues={}
    indices={}
    misses=0
    totals=[]
    records=[]
    for line in proc.stderr.splitlines():
        a=line.split()
        if not a: continue
        if a[0]=='NATIVE_MISS':
            misses+=1
        elif a[0]=='NATIVE_FAMILY':
            k,d,fb,m,P,z,orbit,L,R,eligible,center,radius=map(int,a[1:13])
            target,A=[int(i,16) for i in a[13:15]]
            primes=tuple(map(int,a[15:]))
            assert target==math.isqrt(2*k*n)//(d*m)
            assert z==q and orbit==1<<(q-1) and len(primes)==q and len(set(primes))==q
            assert all(pow((n*k) % p,(p-1)//2,p)==1 for p in primes)
            assert math.prod(primes)==A and A<=2*target and 2*A>=target and A not in families
            assert 0<=center<eligible<=fb and all(p<=P for p in primes)
            families[A]=(k,d,fb,m,P,L,R,eligible,center,radius,target)
            records.append(dict(A_hex=a[14],target_hex=a[13],prime_factors=list(primes)))
        elif a[0]=='NATIVE_POLY':
            A,i,b=int(a[1],16),int(a[2]),int(a[3],16)
            assert A in families and 0<=i<1<<(q-1) and 0<=b<=A//2
            assert b*b%A==(families[A][0]*n)%A
            assert b not in residues.setdefault(A,set()) and i not in indices.setdefault(A,set())
            residues[A].add(b)
            indices[A].add(i)
        elif a[0]=='NATIVE_TOTAL':
            totals.append(tuple(map(int,a[1:])))
    total,=totals
    fa,polys,candidates,full,smooth,partial,positions,success,processed=total
    assert success and misses==0 and len(families)>=fa==len(residues) and full>=smooth and 0<processed<=full
    assert all(s==set(range(len(s))) for s in indices.values())
    assert sum(map(len,residues.values()))==polys and polys*2*m==positions
    assert len({v[:8]+v[10:] for v in families.values()})==1
    result=dict(q=q,cap=cap,bits=int(r['bits']),n_hex=r['n_hex'],k=k,d=d,fb=fb,M=m,
                P=P,L=L,R=R,eligible=eligible,center=center,radius=radius,target_hex=f'{target:x}',
                orbit_polys=1<<(q-1),families_selected=len(families),families_sieved=fa,
                full_orbits=sum(len(s)==1<<(q-1) for s in residues.values()),chooser_misses=misses,
                executed_polys=polys,executed_positions=positions,candidates=candidates,
                distinct_smooth=smooth,distinct_one_lp=partial,distinct_raw=smooth+partial,
                merged_full_from_partials=full-smooth,full_rows=full,processed_rows=processed,
                max_relative_A_error=max(abs(A-target)/target for A in families),
                p_hex=end[0],q_hex=end[1],p_a4=end[2],q_a4=end[3])
    return result,records


def main():
    with FIX.open() as f:
        rows=[r for r in csv.DictReader(f,delimiter='\t') if int(r['bits']) in (198,202,206)]
    assert len(rows)==3
    builds={}
    ledger,details=[],[]
    for q in Q_VALUES:
        mount=OUT/f'q{q}'
        build=json.loads((mount/'native-build.json').read_text())
        assert sha(mount/'retained.dylib')==build['provider']
        builds[mount.name]=build
        for cap in (1,2):
            release(mount,cap,rows)
            for row in rows:
                result,records=inspect(mount,q,cap,row)
                ledger.append(result)
                details.append({'q':q,'cap':cap,'n_hex':row['n_hex'],'families':records})
        print(f'q{q} complete',flush=True)
    assert sha(OUT/'q9/retained.dylib')==sha(BASE/'retained.dylib')
    for r in rows:
        values={tuple(x[k] for k in ['k','d','fb','M','P','L','R','target_hex']) for x in ledger if x['n_hex']==r['n_hex']}
        assert len(values)==1
    with (HERE/'native-check.tsv').open('w') as f:
        out=csv.DictWriter(f,fieldnames=list(ledger[0]),delimiter='\t',lineterminator='\n')
        out.writeheader()
        out.writerows(ledger)
    data=json.dumps(details,separators=(',',':')).encode()
    (HERE/'native-families.json.gz').write_bytes(gzip.compress(data,mtime=0))
    meta=dict(fixtures=sha(FIX),A4=sha(A4),runner=sha(RUNNER),builds=builds)
    (HERE/'native-build.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    main()
