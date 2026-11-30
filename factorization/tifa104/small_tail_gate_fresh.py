"""Replay the fixed 28-bit gate on the existing 40-case, 12-half 80-bit panel."""
import argparse
import csv
from collections import defaultdict
from math import isqrt, prod
import os
from pathlib import Path
import random
import statistics
import subprocess

import bench
import ext_study
import small_tail_gate as training
import square_tail as audit


def odd_plan(half, primes, w):
    sign,_,d,a,b,c = half
    def f(i):
        z = d*(i if sign==1 else -1-i)
        return (a*z+2*b)*z+c
    limit=(1<<63)-1
    assert abs(c)+2*abs(b)*d*(w+2)+a*(d*(w+2))**2<=limit
    assert 2*a*d*d*(w+2)+abs(2*b*d)+a*d*d<=limit
    skip = min(10,1+next(i for i,p in enumerate(primes) if a%p == 0))
    marks = []
    for j,p in enumerate(primes):
        if p == 2 or (j>=skip and a%p): continue
        for root in range(p):
            if f(root)%p: continue
            x,m = root,p
            z = d*(x if sign==1 else -1-x)
            slope = (2*(a*z+b)*d*sign)%p
            while x<w:
                marks.append((x,min(m,w),p))
                y = f(x)
                assert y and y%m == 0
                if m>=w:
                    rem = abs(y)//m
                    while rem%p == 0:
                        marks.append((x,w,p))
                        rem//=p
                    break
                if not slope:
                    assert (y//m)%p != 0
                    break
                x += m*(-(y//m)*pow(slope,-1,p)%p)
                m *= p
    return marks, (f(0),f(1)-f(0),f(2)-2*f(1)+f(0))


def bounded(r, parity, primes):
    # Match the fresh reference's exact convention. A square part is permitted,
    # and every external prime, including even-multiplicity ones, must be <= B.
    if len(parity)>2 or max(parity,default=0)>16384: return False
    sq = isqrt(r//prod(parity))
    for p in primes:
        if sq<=16384: return True
        while sq%p == 0: sq //= p
    return sq<=16384


def prepare(args):
    args.out.mkdir(exist_ok=True)
    frames = (args.panel/'native.txt').read_text()
    manifest = audit.records(args.panel/'inputs.tsv')
    expected = {int(r['n_hex'],16):tuple(int(r[k],16) for k in ('p_hex','q_hex')) for r in manifest}
    certified = {int(r['n_hex'],16):r for r in audit.records(args.panel/'certificates.tsv')}
    contexts = {}
    for line in frames.splitlines():
        tag,*v = line.split()
        if tag=='C':
            n = int(v[0],16)
            ps = tuple(map(int,v[2:]))
            halves = []
            contexts[n]=(ps,halves)
        if tag=='H': halves.append(tuple(map(int,v)))
    primes = [p for p in range(2,16385) if all(p%d for d in range(2,isqrt(p)+1))]
    summary=[]
    with training.run([args.gate],frames) as native, (args.panel/'rough.txt').open() as rr:
        for n,(ps,hs) in contexts.items():
            assert next(native).split()==['C',f'{n:x}']
            total=sum(h[1] for h in hs)
            assert next(rr).split()==['C',f'{n:x}',str(total)]
            hits=[]
            rows=[]
            scores=[]
            for fill,h in enumerate(hs,1):
                sign,w,d,a,b,c=h
                assert w==6000
                assert next(native).startswith('H ')
                half_scores=bytearray()
                scores.append(half_scores)
                for i in range(w):
                    j,mask=next(native).split()
                    half_scores.append(int(j))
                    tag,fi,px,rough=next(rr).split()
                    assert (tag,int(fi),int(px))==('R',fill,i)
                    if int(mask,16) & (1<<17):
                        r=int(rough,16)
                        z=d*(i if sign>0 else -1-i)
                        u=a*z+b
                        v=a*((a*z+2*b)*z+c)
                        rows.append((fill,u,r,v))
                        hits.append((fill-1)*w+i)
            par=audit.prime_parities(args.oracle, [r for _,_,r,_ in rows])
            allowed={r for r,v in par.items() if bounded(r,v,primes)}
            selected=[]
            seen=set()
            for rec in rows:
                _,u,r,_=rec
                if r in allowed and abs(u) not in seen:
                    seen.add(abs(u));selected.append(rec)
            live=audit.peel(selected,par)
            rank,fill,g,u=audit.solve(n,ps,live,par,expected[n])
            stop=audit.offset(hs,fill,u) if fill else total
            assert stop>=int(certified[n]['paid_positions'])
            through=[i for i in hits if i<stop]
            checksum=sum((j+1)*(i+1) for j,i in enumerate(through))
            lines=[f'C {n:x}']
            budget=stop
            marks_count=0
            for h,score in zip(hs,scores,strict=True):
                if not budget: break
                w=min(budget,h[1]);budget-=w
                marks,coeff=odd_plan(h,ps,w)
                lines.extend(['H '+' '.join(map(str,(w,*coeff))), 'S '+score[:w].hex()])
                lines.extend('P '+' '.join(map(str,row)) for row in marks)
                marks_count+=sum(1+(w-1-x)//m for x,m,p in marks)
            assert not budget
            lines.append(f'E {len(through)} {checksum}')
            (args.out/f'{n:x}.plan').write_text('\n'.join(lines)+'\n')
            summary.append([f'{n:x}',total,len(hits),len(selected),len(live),rank,fill,stop,len(through),marks_count,f'{g:x}' if g else '-'])
        assert next(native,None) is None and next(rr,None) is None
    bench.write_table(args.out/'factors.tsv','n_hex positions candidates bounded_rows core_rows nullity first_fill paid_positions candidates_until_stop paid_odd_marks factor_hex',summary)


def verify_scores(args):
    cases=audit.records(args.panel/'inputs.tsv')
    frames=(args.panel/'native.txt').read_text()
    env=dict(os.environ, TIFA_TUNING_DIR=str(args.grid.resolve().parent), OMP_NUM_THREADS='1',
             COFACTOR_WINDOW_LIMITS=','.join('12' for _ in cases))
    proc=subprocess.run([args.capture],input=ext_study.payload(cases),env=env,text=True,capture_output=True,check=True)
    for row,ref in zip(csv.DictReader(proc.stdout.splitlines(),delimiter='\t'),cases,strict=True):
        assert all(row[k]==ref[k] for k in bench.FIELDS) and row['fallback']=='0'
    counts=defaultdict(lambda:[0,0,0])
    with training.run([args.gate],frames) as native:
        for line in proc.stderr.splitlines():
            tag,*v=line.split()
            if tag=='C':
                hn=v[0]
                assert next(native).split()==['C',hn]
            elif tag=='H':
                fill,sign,w,th,q2=map(int,v[:5])
                if fill<=12:
                    assert next(native).startswith('H ')
                    scores=[int(next(native).split()[0]) for _ in range(w)]
                    expected={i:s for i,s in enumerate(scores) if s>th-8}
            elif tag=='W':
                i,x,byte,score=map(int,v)
                assert fill<=12 and expected.pop(i)==score and byte==(th-score)%256
            else:
                this,mx,near=map(int,v)
                assert tag=='V' and this==fill<=12 and not expected and max(scores)==mx
                assert sum(s>th-8 for s in scores)==near
                counts[hn][0]+=1;counts[hn][1]+=w;counts[hn][2]+=near
        assert next(native,None) is None
    assert len(counts)==40 and all(x[0]==12 for x in counts.values())
    bench.write_table(args.out/'score-check.tsv','n_hex halves physical_positions native_low8_scores',[[n,*v] for n,v in counts.items()])


def measure(args):
    cases = audit.records(args.panel/'inputs.tsv')
    schedules = {r['n_hex']:(args.out/(r['n_hex']+'.plan')).read_text() for r in cases}
    checks = {r['n_hex']:int(r['candidates_until_stop']) for r in audit.records(args.out/'factors.tsv')}
    values = defaultdict(list)
    obs=[]
    env=dict(os.environ,TIFA_TUNING_DIR=str(args.grid.resolve().parent),OMP_NUM_THREADS='1')
    for rep in range(8):
        seq=cases[::1 if rep%2==0 else -1]
        j=rep*7%len(seq);seq=seq[j:]+seq[:j]
        for arm in (('combined','gate') if rep%2==0 else ('gate','combined')):
            if arm=='gate':
                p=subprocess.run([args.scan],input=''.join(schedules[r['n_hex']] for r in seq),text=True,capture_output=True,check=True)
                assert not p.stderr
                for line,ref in zip(p.stdout.splitlines(),seq,strict=True):
                    hn,ns,count=line.split()
                    assert hn==ref['n_hex'] and int(count)==checks[hn]
                    values[hn,arm].append(int(ns));obs.append((rep,arm,hn,int(ns)))
            else:
                p=subprocess.run([args.base],env=env,input=ext_study.payload(seq),text=True,capture_output=True,check=True)
                assert not p.stderr
                for r,ref in zip(csv.DictReader(p.stdout.splitlines(),delimiter='\t'),seq,strict=True):
                    assert all(r[k]==ref[k] for k in bench.FIELDS) and r['fallback']=='0'
                    ns=int(r['wall_ns']);hn=r['n_hex'];values[hn,arm].append(ns);obs.append((rep,arm,hn,ns))
    bench.write_table(args.out/'times.tsv','round arm n_hex wall_ns',obs)
    pairs=[tuple(statistics.median(values[r['n_hex'],k])/1000 for k in ('combined','gate')) for r in cases]
    control,gate=map(statistics.mean,zip(*pairs))
    rng=random.Random(499823);boot=[]
    for _ in range(4999):
        pair=[rng.choice(pairs) for _ in pairs]; x,y=map(sum,zip(*pair));boot.append(x/y)
    boot.sort()
    bench.write_table(args.out/'timing-summary.tsv','cases replicates complete_us gate_us complete_div_gate ci_lo ci_hi gate_faster',[[len(pairs),8,control,gate,control/gate,boot[124],boot[4874],sum(x>y for x,y in pairs)]])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','measure','verify-scores'])
    for k in ('panel','out','gate','oracle','scan','base','grid'):
        parser.add_argument(k,type=lambda s:Path(s).resolve())
    parser.add_argument('--capture',type=lambda s:Path(s).resolve())
    args=parser.parse_args()
    {'prepare':prepare,'measure':measure,'verify-scores':verify_scores}[args.action](args)
