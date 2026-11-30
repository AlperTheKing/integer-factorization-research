"""Check signed choices, polynomial identities, actual factor witnesses and candidate rows."""
import argparse
import csv
import ctypes
from math import gcd, isqrt
from pathlib import Path
import os
import sys
import tempfile

from measure import HERE, SIGNED, read, save
sys.path.insert(0,str(HERE.parents[1]/'tifa104'))
from monic_twoside_check import PRIMES, IDS, factor, smooth

MASK=(1<<64)-1
STAGES=('negoriginal','negpositive','negnegative','negchoice')
def library(path):
    d=ctypes.CDLL(str(path.resolve()))
    d.signed_choice.argtypes=[ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint32]
    d.signed_factor.argtypes=d.signed_choice.argtypes
    d.signed_factor.restype=ctypes.c_uint64
    d.monic_work.argtypes=[ctypes.c_uint32]
    d.monic_work.restype=ctypes.c_uint32
    return d

def verify(n,k,lines,blocks,rows,hit,whole):
    disc=k*n
    native=[p for p in PRIMES[1:] if pow(disc,(p-1)//2,p) in (0,1)][:96]
    base={p:i+2 for i,p in enumerate(native)}
    base[2]=1
    frames=[]
    count=0
    for line in lines:
        op,*args=line.split()
        if op=='B':
            u,step,q=map(int,args)
            assert abs(step)==2*q*q and (u*u-disc)%(4*q*q)==0
            frames.append((u,step,q,[]))
        else:
            assert op=='R'
            u,f,q=map(int,args[:3])
            leftmask=int(args[3],16)
            large=list(map(int,args[4:]))
            start,step,scale,seen=frames[-1]
            cand=[i for z in (u,-u) for i,rem in [divmod(z-start,step)] if rem==0 and 0<=i<1536]
            assert len(cand)==1 and (not seen or seen[-1]<cand[0])
            seen.append(cand[0]); count+=1
            assert q==scale and u*u-disc==4*q*q*f and (not k<0 or f>0)
            native_mask=int(f<0)
            external=[]
            for p,e in factor(abs(f)):
                if e%2:
                    if p in base: native_mask ^= 1<<base[p]
                    else: external.append(IDS[p]-1)
            assert leftmask==native_mask and sorted(external)==sorted(p for p in large if p)
    assert count==rows and len(frames)==blocks
    num_positions=0
    if whole:
        for j,(start,step,scale,seen) in enumerate(frames):
            limit=seen[-1]+1 if hit and j==len(frames)-1 else 1536
            wanted=[]
            for i in range(limit):
                u=start+step*i
                f=(u*u-disc)//(4*scale*scale)
                if smooth(abs(f)) and sum(e%2 for p,e in factor(abs(f)) if p not in base)<=2:
                    wanted.append(i)
            assert wanted==seen
            num_positions+=limit
    return num_positions

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('audit',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    ordinary=library(SIGNED)
    checked=library(args.audit)
    panel=[r for r in read(HERE/'inputs.tsv') if r['panel']=='holdout' and int(r['bits'])<=96]
    results=[]
    expanded=set()
    for r in panel:
        n=int(r['n_hex'],16)
        for mode,name in enumerate(STAGES):
            k=checked.signed_choice(n&MASK,n>>64,mode)
            assert k*n%8==1
            with tempfile.TemporaryFile('w+b') as temp:
                old=os.dup(2)
                try:
                    os.dup2(temp.fileno(),2)
                    div=checked.signed_factor(n&MASK,n>>64,mode)
                finally:
                    os.dup2(old,2);os.close(old)
                temp.seek(0)
                data=temp.read().decode().splitlines()
            assert div==ordinary.signed_factor(n&MASK,n>>64,mode)
            assert not div or div in (int(r['p_hex'],16),int(r['q_hex'],16))
            blocks,eligible,deps=(checked.monic_work(i) for i in range(3))
            # All rows at both signs, plus the complete coordinate stream for one
            # positive and one negative sample at the smallest width.
            whole=r['bits']=='72' and (k>0) not in expanded
            pts=verify(n,k,data,blocks,eligible,div,whole)
            if whole: expanded.add(k>0)
            results.append(dict(n_hex=r['n_hex'],bits=r['bits'],shape=r['shape'],arm=name,k=k,
                                blocks=blocks,emitted_rows=eligible,dependencies=deps,exhaustive_positions=pts,
                                factor_hex=f'{div:x}' if div else '-'))
    assert len(results)==288 and len(expanded)==2
    save(args.out,list(results[0]),results)
    print(len(results),'arithmetic replays;',sum(r['emitted_rows'] for r in results),'verified rows')
if __name__=='__main__':
    main()
