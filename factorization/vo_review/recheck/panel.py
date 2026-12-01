import argparse
import csv
import importlib.util
import random
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("exact_primes",HERE.parent/"measure/panel.py")
primes=importlib.util.module_from_spec(spec)
spec.loader.exec_module(primes)

def rows(path):
    for line in path.read_text().splitlines():
        parts=line.split()
        if parts and parts[0].isdigit():
            bits,idx,n,p,q=map(int,parts)
            yield bits,idx,n,min(p,q),max(p,q)

def main():
    ap=argparse.ArgumentParser()
    for arg in ['reference','holdout','dev','output']:
        ap.add_argument('--'+arg,type=Path,required=True)
    a=ap.parse_args()
    data=[];seen=set()
    for panel,path in [('reference',a.reference),('holdout',a.holdout),('dev',a.dev)]:
        for bits,idx,n,p,q in rows(path):
            if panel!='dev' and bits in [60,100,128]:
                assert n not in seen and p*q==n and n.bit_length()==bits
                data.append((panel,idx,bits,n,p,q))
            seen.add(n)
    rng=random.Random(0x79a126cd0f43be87)
    for bits in (60,100,128):
        for j in range(16):
            while True:
                p,q=sorted((primes.prime(rng,bits//2),primes.prime(rng,bits//2)))
                n=p*q
                if n.bit_length()==bits and p!=q and n not in seen:
                    seen.add(n);data.append(('fresh',j,bits,n,p,q));break
    with a.output.open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('panel idx bits n p q'.split());w.writerows(data)
if __name__=='__main__':main()
