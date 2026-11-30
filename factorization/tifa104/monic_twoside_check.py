"""Verify emitted relations and first productive prefixes independently of the Rust graph."""
import argparse
import csv
from math import gcd, isqrt, prod
from pathlib import Path

import bench
import ext_study
from monic_twoside_study import HERE, panel80

BOUND=16_384
PRIMES=[p for p in range(2,BOUND+1) if all(p%d for d in range(2,isqrt(p)+1))]
IDS={p:i+1 for i,p in enumerate(PRIMES)}
PRODUCT=prod(PRIMES)


def factor(v):
    atoms=[]
    for p in PRIMES:
        if p*p>v:
            break
        e=0
        while v%p==0:
            v//=p
            e+=1
        if e:
            atoms.append((p,e))
    if v>1:
        atoms.append((v,1))
    return atoms


def smooth(v):
    shared=gcd(v,PRODUCT)
    while shared>1:
        v//=shared
        shared=gcd(v,shared)
    return v==1


def verify(n,lines,summary,exhaustive):
    hit,blocks,count,deps=summary
    kn=(n%8)*n
    native=[p for p in PRIMES[1:] if pow(kn,(p-1)//2,p) in (0,1)][:96]
    compact={p:i+2 for i,p in enumerate(native)}
    compact[2]=1
    pivots={}
    rows=[]
    dependency_count,first,divisor,checked_coords=0,0,0,0
    geometry=[]
    for line in lines:
        tag,*vals=line.split()
        if tag=='B':
            u0,step,scale=map(int,vals)
            geometry.append((u0,step,scale,[]))
            assert abs(step)==2*scale*scale and u0&1
            assert (u0*u0-kn)%(4*scale*scale)==0
            continue
        assert tag=='R'
        u,f,scale=map(int,vals[:3])
        native_bits=int(vals[3],16)
        end_a,end_b=map(int,vals[4:])
        u0,step,announced,positions=geometry[-1]
        jlist=[(v-u0)//step for v in (u,-u) if (v-u0)%step==0 and 0<=(v-u0)//step<1536]
        assert len(jlist)==1 and (not positions or positions[-1]<jlist[0])
        positions.append(jlist[0])
        assert announced==scale and u*u-kn==4*scale*scale*f and gcd(n,u)==1
        atoms=factor(abs(f))
        assert prod(p**e for p,e in atoms)==abs(f) and all(p in IDS for p,e in atoms)
        local=full=int(f<0)
        external=[]
        for p,e in atoms:
            if e&1:
                full ^= 1<<IDS[p]
                if p in compact:
                    local ^= 1<<compact[p]
                else:
                    external.append(IDS[p]-1)
        assert local==native_bits and sorted(external)==sorted(v for v in [end_a,end_b] if v)
        mask=1<<len(rows)
        rows.append((u,f,scale))
        while full:
            j=full.bit_length()-1
            if j not in pivots:
                pivots[j]=full,mask
                break
            prior,ids=pivots[j]
            full^=prior
            mask^=ids
        if not full:
            dependency_count+=1
            x,y2,scales=1,1,1
            while mask:
                bit=mask & -mask
                uu,ff,aa=rows[bit.bit_length()-1]
                x=(x*uu)%n
                y2*=ff
                scales=(scales*2*aa)%n
                mask^=bit
            assert y2>0
            y=isqrt(y2)
            assert y*y==y2 and (x*x-(y*scales)**2)%n==0
            g=gcd(n,x-y*scales)
            if 1<g<n and not first:
                first=len(rows)
                divisor=g
    assert len(geometry)==blocks and len(rows)==count and dependency_count==deps
    assert first==(len(rows) if hit else 0)
    if exhaustive:
        for i,(u0,step,scale,offered) in enumerate(geometry):
            width=offered[-1]+1 if hit and i==len(geometry)-1 else 1536
            eligible=[]
            for j in range(width):
                u=u0+step*j
                v=abs((u*u-kn)//(4*scale*scale))
                if smooth(v) and sum(e%2 for p,e in factor(v) if p not in compact)<=2:
                    eligible.append(j)
            assert eligible==offered
            checked_coords+=width
    return (blocks,count,deps,first,f'{divisor:x}',checked_coords)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('build','grid','results'):
        ap.add_argument(key,type=lambda v:Path(v).resolve())
    a=ap.parse_args()
    out=[]
    for name,path in [('existing',HERE/'square_tail-stage-inputs.tsv'),
                      ('fresh',a.results/'monic_twoside-inputs.tsv')]:
        panel=panel80(path)
        for arm in ('monic','multiple'):
            records,log=ext_study.call(a.build/(arm+'-audit'),panel,a.grid.parent)
            block=[]
            q=0
            for line in log.splitlines():
                if line.startswith(('B ','R ')):
                    block.append(line)
                    continue
                hn,*summary=line.split()
                assert hn==records[q]['n_hex']
                result=verify(int(hn,16),block,list(map(int,summary)),q==0)
                assert result[-2] in ('0',records[q]['p_hex'],records[q]['q_hex'])
                out.append((name,arm,hn,*result))
                q+=1
                block=[]
            assert not block and q==40
    bench.write_table(a.results/'monic_twoside-verification.tsv',
        'panel arm n_hex blocks offered dependencies first_productive_row factor_hex exhaustive_coords',out)


if __name__=='__main__':main()
