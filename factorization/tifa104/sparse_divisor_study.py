"""Test a union of minimal smooth-divisor progressions against actual square dependencies."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import itertools
import json
from math import isqrt
from pathlib import Path
import subprocess

import square_tail as audit
from small_tail_gate_fresh import bounded

HERE = Path(__file__).resolve().parent
Y_VALUES = (13, 31, 61, 127)
EXPONENTS = tuple(range(1, 13))
SMALL = [p for p in range(2,16385) if all(p % i for i in range(2,isqrt(p)+1))]


def put(path, rows):
    with path.open('w') as f:
        w=csv.DictWriter(f,rows[0].keys(),delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def cases(fresh):
    if fresh:
        with gzip.open(HERE/'square_tail-stage-native.txt.gz','rt') as f:
            frames=f.read()
        labels={int(r['n_hex'],16):tuple(int(r[c],16) for c in ('p_hex','q_hex')) for r in audit.records(HERE/'square_tail-stage-inputs.tsv')}
        stops={int(r['n_hex'],16):int(r['paid_positions']) for r in audit.records(HERE/'square_tail-stage-certificates.tsv')}
    else:
        _,labels,frames=audit.load()
        stops={int(r['n_hex'],16):int(r['first_position']) for r in audit.records(HERE/'square_tail-caps.tsv') if r['max_odd']=='2' and r['bound']=='16384'}
    for group in frames.strip().split('\nE'):
        group=group.strip()
        if not group: continue
        head,*body=group.splitlines()
        _,hn,k,*primes=head.split()
        n=int(hn,16)
        if n.bit_length()!=80: continue
        hs=[tuple(map(int,l.split()[1:])) for l in body]
        yield n,group+'\nE\n',list(map(int,primes)),hs,labels[n],stops[n]


def class_rows(records,n,hs,prime_oracle,fresh):
    residues=[r[2] for r in records]
    parity=audit.prime_parities(prime_oracle,residues)
    if fresh:
        keep={r for r,v in parity.items() if bounded(r,v,SMALL)}
    else:
        keep={r for r,v in parity.items() if len(v)<=2 and max(v,default=0)<=16384}
    valid=[]
    pos=[]
    seen=set()
    for j,(fill,i,r) in enumerate(records):
        if r not in keep: continue
        sign,w,d,a,b,c=hs[fill-1]
        assert j==(fill-1)*6000+i and 0<=i<w
        z=d*(i if sign==1 else -1-i)
        u=a*z+b
        v=a*((a*z+2*b)*z+c)
        assert (u*u-v)%n==0
        if abs(u) not in seen:
            seen.add(abs(u))
            pos.append(j)
            valid.append((fill,u,r,v))
    return parity,valid,pos


def checked_scores(mode,exe,frames,y,t):
    return subprocess.check_output([exe,mode,str(y),str(t)],input=frames.encode())


def rank(n,hs,ps,labels,rows,parity):
    live=audit.peel(rows,parity)
    null,fill,g,final_u=audit.solve(n,ps,live,parity,labels)
    stop=audit.offset(hs,fill,final_u) if fill else sum(h[1] for h in hs)
    return null,g,stop


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=['discover','freeze','holdout'])
    ap.add_argument('binary',type=Path)
    ap.add_argument('oracle',type=Path)
    ap.add_argument('rough',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    def dest(tag):return args.out/('sparse_divisor-'+tag)
    if args.action=='freeze':
        rows=audit.records(dest('discovery.tsv'))
        groups=defaultdict(list)
        for r in rows: groups[(int(r['y']),int(r['t']))].append(r)
        result=min(groups,key=lambda yt:(-sum(r['factor_hex']!='-' for r in groups[yt]),sum(int(r['candidates']) for r in groups[yt]),*yt))
        frozen=dict(y=result[0],t=result[1],selection='maximize discovery splits then minimize unique physical candidates, then smaller y,T',grid=[Y_VALUES,EXPONENTS],
                    source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),rust_sha256=hashlib.sha256((HERE/'sparse_divisor.rs').read_bytes()).hexdigest())
        with dest('freeze.json').open('x') as f: json.dump(frozen,f,indent=2);f.write('\n')
        print(frozen)
        return
    fresh=args.action=='holdout'
    if fresh:
        frozen=json.loads(dest('freeze.json').read_text())
        assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==frozen['source_sha256']
        assert hashlib.sha256((HERE/'sparse_divisor.rs').read_bytes()).hexdigest()==frozen['rust_sha256']
        selected=[(frozen['y'],frozen['t'])]
    else: selected=[(y,1<<exp) for y,exp in itertools.product(Y_VALUES,EXPONENTS)]
    stats=[]
    args.out.mkdir(exist_ok=True)
    with args.rough.open() as f:
        for n,frames,ps,hs,labels,ref_stop in cases(fresh):
            total=sum(h[1] for h in hs)
            assert next(f).split()==['C',f'{n:x}',str(total)]
            physical=[]
            for i in range(total):
                tag,h,j,r=next(f).split()
                assert tag=='R'
                physical.append((int(h),int(j),int(r,16)))
            par,valid,pos=class_rows(physical,n,hs,args.oracle,fresh)
            _,control,baseline=rank(n,hs,ps,labels,valid,par)
            assert baseline==ref_stop
            dense=checked_scores('reference',args.binary,frames,0,0)
            assert len(dense)==4*total
            for y,t in selected:
                profile=dense[Y_VALUES.index(y)::4]
                exp=t.bit_length()-1
                hist=Counter(profile)
                selected_count=sum(k for s,k in hist.items() if s>=exp)
                chosen=[r for i,r in zip(pos,valid,strict=True) if profile[i]>=exp]
                null,g,stop=rank(n,hs,ps,labels,chosen,par)
                assert not g or stop>=baseline
                row=dict(n_hex=f'{n:x}',y=y,t=t,positions=total,candidates=selected_count,bounded_rows=len(chosen),
                        nullity=null,first_or_complete=stop,factor_hex=f'{g:x}' if g else '-')
                if fresh:
                    bitmap=checked_scores('sparse',args.binary,frames,y,t)
                    assert bitmap==bytes(s>=exp for s in profile)
                    budget=stop
                    prefix=[frames.splitlines()[0]]
                    for sign,w,d,a,b,c in hs:
                        if not budget: break
                        use=min(w,budget);budget-=use
                        prefix.append(f'H {sign} {use} {d} {a} {b} {c}')
                    frame='\n'.join(prefix+['E',''])
                    times=checked_scores('time',args.binary,frame,y,t).decode().split()
                    hn,_,count,check,*cost=times
                    assert hn==f'{n:x}' and int(count)==sum(bitmap[:stop]) and int(check)==sum(i+1 for i,s in enumerate(bitmap[:stop]) if s)
                    row['paid_candidates']=int(count)
                    row['sum_offsets']=int(check)
                    row.update(dict(zip(('base_tests','lift_tests','inverses','joins','root_classes','nonempty_classes','visits'),map(int,cost),strict=True)))
                    (args.out/(hn+'.frames')).write_text(frame)
                stats.append(row)
            print(f'{n:x} {len(valid)} rows; {len(stats)} configurations',flush=True)
    put(dest('holdout.tsv' if fresh else 'discovery.tsv'),stats)


if __name__=='__main__':main()
