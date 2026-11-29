"""Check each emitted native extra row as an exact signed square congruence."""
import argparse
import csv
import io
import math
from pathlib import Path
import subprocess
import sys


def prime(p):
    return p>=2 and all(p%i for i in range(2,math.isqrt(p)+1))


def verify_trace(src,count):
    lines=src.splitlines()
    edges=squares=singles=bases=0
    allowed=set()
    for record in lines:
        kind,*fields=record.split()
        if kind=="B":
            ns,ks,nb,*ps=fields
            n,k,nb=int(ns,16),int(ks),int(nb)
            primes=list(map(int,ps))
            base=primes[:nb]
            anchors=primes[nb:]
            assert len(anchors)==count and len(set(base))==len(base)
            list2=[]
            p=max(base)
            while len(list2)<count:
                p+=1
                if prime(p) and pow(n*k,(p-1)//2,p)==1:
                    list2.append(p)
            assert list2==anchors
            allowed=set(base)
            bases+=1
            continue
        assert kind=="E"
        a,b,x,ell,q,used,*factors=map(int,fields)
        assert ell in anchors and len(factors)==used and ell in factors
        assert len([p for p in factors if p not in allowed])==1
        delta=(a*x+b)**2-n*k
        assert delta and delta%a==0
        assert abs(delta)==math.prod(factors)*q
        assert q==1 or (q not in allowed and 1<q<2**20 and prime(q))
        if q==1:
            singles+=1
        else:
            assert q not in anchors or ell<=q
            edges+=1
            squares+=q==ell
    return bases,singles,edges,squares


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('exe',type=Path)
    ap.add_argument('panel',type=Path)
    args=ap.parse_args()
    writer=None
    for j,count in enumerate((0,0,0,0,4,4,16,16)):
        run=subprocess.run([str(args.exe),'--once',str(j)],input=args.panel.read_text(),
                           capture_output=True,text=True,check=True)
        rows=list(csv.DictReader(io.StringIO(run.stdout),delimiter='\t'))
        if not writer:
            keys=[k for k in rows[0] if k not in ('wall_ns','cpu_ns')]
            writer=csv.DictWriter(sys.stdout,keys,delimiter='\t',lineterminator='\n',extrasaction='ignore')
            writer.writeheader()
        totals=tuple(sum(int(r[k]) for r in rows) for k in ('attempts','one','two','square'))
        assert totals==verify_trace(run.stderr,count),(j,totals)
        if j in (4,6): assert totals[2:]==(0,0)
        writer.writerows(rows)


if __name__=='__main__': main()
