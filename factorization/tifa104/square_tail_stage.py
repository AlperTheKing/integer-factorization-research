"""Fresh bounded-graph certificate and optimistic direct byte-sieve timing."""
import argparse
from array import array
from collections import Counter, defaultdict
import csv
import io
import os
from math import gcd,isqrt,prod
from pathlib import Path
import random
import statistics
import subprocess
import bench
import ext_study
import square_tail as audit

ROOT=Path(__file__).resolve().parent
SEEDS=tuple(range(499823,499833))
CAP=16384
CUTOFF=12


def fresh(out, pari, capture, grid):
    ext_study.SEEDS,ext_study.WIDTHS=SEEDS,(80,)
    rows=ext_study.generate(pari)
    manifest=out/'inputs.tsv'
    by_n={int(r['n_hex'],16):r for r in rows}
    assert len(by_n)==len(rows)==40
    for path in ROOT.parent.glob('**/*inputs*.tsv'):
        if path.resolve() in (manifest.resolve(),(ROOT/'square_tail-stage-inputs.tsv').resolve()):
            continue
        with path.open() as f:
            rd=csv.DictReader((x for x in f if not x.startswith('#')),delimiter='\t')
            if rd.fieldnames and 'n_hex' in rd.fieldnames:
                assert not any(int(r['n_hex'],16) in by_n for r in rd if r['n_hex']),path
    manifest.write_text(ext_study.payload(rows))
    run=subprocess.run([capture],input=ext_study.payload(rows),text=True,capture_output=True,
        check=True,env=dict(os.environ,TIFA_TUNING_DIR=str(grid.parent),OMP_NUM_THREADS='1'))
    for row,check in zip(rows,csv.DictReader(io.StringIO(run.stdout),delimiter='\t'),strict=True):
        assert all(row[k]==check[k] for k in bench.FIELDS) and check['fallback']=='0'
    contexts={}
    frames=[]
    for line in run.stderr.splitlines():
        tag,*args=line.split()
        if tag=='C':
            n=int(args[0],16)
            assert n in by_n and n not in contexts
            if contexts: frames.append('E')
            k=int(args[1]); ps=tuple(map(int,args[3:]))
            frames.append(' '.join(('C',args[0],str(k),*map(str,ps))))
            halves=[]
            contexts[n]=(k,ps,halves)
        else:
            assert tag=='H'
            fill,sign,w,_,q2=map(int,args[:5])
            if fill>CUTOFF: continue
            a,b,c=(int(v,16) for v in args[5:])
            assert b*b-a*c==k*n and fill==len(halves)+1 and w==6000
            h=(sign,w,1+q2,a,b,c)
            halves.append(h)
            frames.append('H '+' '.join(map(str,h)))
    frames.append('E')
    assert set(contexts)==set(by_n)
    (out/'native.txt').write_text('\n'.join(frames)+'\n')
    return by_n,contexts


def primes_and_tables():
    small=bytearray([1])*(CAP+1)
    for p in range(2,isqrt(CAP)+1):
        if small[p]:
            small[p*p::p]=bytes(len(small[p*p::p]))
    ps=[p for p in range(2,CAP+1) if small[p]]
    roots={}
    for p in ps:
        table=array('H',[65535])*p
        for x in range(p//2+1):
            table[x*x%p]=x
        roots[p]=table
    return ps,roots


def qualifying_oracle(rough, context, n, labels, oracle, ps):
    _,base,halves=context
    par=audit.prime_parities(oracle,(r for _,_,r in rough))
    def keep(r,odd):
        if len(odd)>2 or max(odd,default=0)>CAP:
            return False
        sq=isqrt(r//prod(odd))
        if sq<=CAP: return True
        for p in ps:
            while not sq%p: sq//=p
            if sq<=CAP: return True
        return False
    selected={r for r,p in par.items() if keep(r,p)}
    rows=[]
    seen=set()
    # A nonunit numerator could directly yield a split; check all physical
    # coordinates, including ineligible ones, against the independent labels.
    for sign,width,d,a,b,c in halves:
        for ell in labels:
            assert gcd(d*a,ell)==1
            x=(-b*pow(d*a,-1,ell))%ell
            assert (x if sign>0 else ell-1-x)>=width
    for fill,pos,r in rough:
        if r not in selected: continue
        sign,w,d,a,b,c=halves[fill-1]
        dx=d*(pos if sign>0 else -1-pos)
        u=a*dx+b
        v=a*((a*dx+2*b)*dx+c)
        assert u*u-v==context[0]*n and 0<=pos<w
        if abs(u) not in seen:
            rows.append((fill,u,r,v))
            seen.add(abs(u))
    live=audit.peel(rows,par)
    result=[]
    null,fill,fac,u=audit.solve(n,base,live,par,labels,result)
    witness=sorted(audit.offset(halves,h,left) for h,left in result)
    cost=audit.offset(halves,fill,u) if fill else sum(h[1] for h in halves)
    assert not result or witness[-1]==cost
    return len(rows),len(live),null,fill,cost,fac,witness


def schedule(context,n,positions,ps,tables):
    k,_,halves=context
    roots={p:tables[p][(k*n)%p] for p in ps if p>=17}
    roots={p:t for p,t in roots.items() if t!=65535}
    lines=[]
    total=0
    marks=0
    for sign,w,d,a,b,c in halves:
        width=min(positions,w)
        if not width: break
        positions-=width
        lines.append(f'H {width}')
        for p,t in roots.items():
            if not a%p:
                coords={(-c*pow(2*d*b,-1,p))%p}
            else:
                inv=pow(d*a,-1,p)
                coords={((s-b)*inv)%p for s in (t,-t)}
            if sign<0: coords={p-1-x for x in coords}
            starts=sorted(i for i in coords if i<width)
            if not starts: continue
            lines.append(f'P {p} '+' '.join(map(str,starts)))
            for i in starts:
                x=(i if sign>0 else -1-i)*d
                assert ((a*x+2*b)*x+c)%p==0
                hits=1+(width-1-i)//p
                total+=(p.bit_length()-1)*(hits*(i+1)+p*hits*(hits-1)//2)
                marks+=hits
    assert positions==0
    return f'C {n:x} {total}\n'+'\n'.join(lines)+'\nE\n',marks


def prepare(a):
    by_n,contexts=fresh(a.out,a.pari,a.capture,a.grid)
    ps,tables=primes_and_tables()
    with (a.out/'native.txt').open() as src, (a.out/'rough.txt').open('w') as dst:
        subprocess.run([a.sieve,'--all-narrow'],stdin=src,stdout=dst,check=True)
    cases=[]
    proofs=[]
    def finish(n,rough):
        _,_,hs=contexts[n]
        assert len(rough)==sum(h[1] for h in hs)
        labels=tuple(int(by_n[n][key],16) for key in ('p_hex','q_hex'))
        rows,core,null,first,positions,factor,witness=qualifying_oracle(rough,contexts[n],n,labels,a.oracle,ps)
        sched,marks=schedule(contexts[n],n,positions,ps,tables)
        (a.out/f'{n:x}.plan').write_text(sched)
        proofs.append((f'{n:x}',contexts[n][0],','.join(map(str,witness)),f'{factor:x}' if factor else '-'))
        cases.append((f'{n:x}',len(hs),rows,core,null,first,positions,marks,f'{factor:x}' if factor else '-'))
    n=0
    with (a.out/'rough.txt').open() as r:
        for line in r:
            tag,*args=line.split()
            if tag=='C':
                if n: finish(n,rough)
                n=int(args[0],16);rough=[]
            else:
                assert tag=='R'
                rough.append((int(args[0]),int(args[1]),int(args[2],16)))
        if n: finish(n,rough)
    bench.write_table(a.out/'witnesses.tsv','n_hex multiplier positions factor_hex',proofs)
    bench.write_table(a.out/'certificates.tsv','n_hex captured_halves qualifying_rows core_rows nullity first_fill paid_positions marks factor_hex',cases)


def projection_data(out):
    certificates={r['n_hex']:int(r['paid_positions']) for r in audit.records(out/'certificates.tsv')}
    frames={}
    for line in (out/'native.txt').read_text().splitlines():
        tag,*args=line.split()
        if tag=='C':
            hn,k=args[:2]
            left=certificates[hn]
            start=(out/f'{hn}.plan').open()
            with start:
                _,check_id,wanted=start.readline().split()
            assert hn==check_id
            current=[f'C {hn} {k} {wanted}']
        if tag=='H' and left:
            w=min(int(args[1]),left)
            current.append('H '+' '.join((args[0],str(w),*args[2:])))
            left-=w
        if tag=='E':
            assert not left
            frames[hn]='\n'.join([*current,'E',''])
    return frames


def time_pairs(a):
    with (a.out/'inputs.tsv').open() as f:
        cases=list(csv.DictReader(f,delimiter='\t'))
    sched={r['n_hex']:(a.out/f"{r['n_hex']}.plan").read_text() for r in cases}
    phase='marks' if a.action=='measure' else 'project'
    if phase=='project':
        sched=projection_data(a.out)
    stem='' if phase=='marks' else 'project-'
    obs=[]
    env=dict(os.environ,TIFA_TUNING_DIR=str(a.grid.parent),OMP_NUM_THREADS='1')
    for rep in range(8):
        seq=cases[::1 if rep%2==0 else -1]
        j=rep*7%len(seq);seq=seq[j:]+seq[:j]
        for arm in (('combined',phase) if rep%2==0 else (phase,'combined')):
            if arm=='combined':
                run=subprocess.run([a.base],env=env,input=ext_study.payload(seq),text=True,capture_output=True,check=True)
                records=csv.DictReader(io.StringIO(run.stdout),delimiter='\t')
                assert not run.stderr
                for r,x in zip(seq,records,strict=True):
                    assert all(r[k]==x[k] for k in bench.FIELDS) and x['fallback']=='0'
                    obs.append((rep,arm,r['n_hex'],int(x['wall_ns'])))
            else:
                run=subprocess.run([a.stage],input=''.join(sched[r['n_hex']] for r in seq),
                                   text=True,capture_output=True,check=True)
                for row,exp in zip(run.stdout.splitlines(),seq,strict=True):
                    hn,ns,_=row.split()
                    assert hn==exp['n_hex'] and int(ns)>0
                    obs.append((rep,arm,hn,int(ns)))
    bench.write_table(a.out/(stem+'times.tsv'),'round arm n_hex wall_ns',obs)
    timed=defaultdict(list)
    for _,arm,hn,ns in obs: timed[hn,arm].append(ns)
    pairs=[tuple(statistics.median(timed[r['n_hex'],k])/1000 for k in ('combined',phase)) for r in cases]
    combined,marks=map(statistics.mean,zip(*pairs))
    rng=random.Random(499823);boot=[]
    for _ in range(4999):
        pair=[rng.choice(pairs) for _ in pairs]
        x,y=map(sum,zip(*pair));boot.append(x/y)
    boot.sort()
    bench.write_table(a.out/(stem+'timing-summary.tsv'),'inputs repetitions complete_us mark_us complete_div_mark ci_lo ci_hi marks_faster',
                      [[len(pairs),8,combined,marks,combined/marks,boot[124],boot[4874],sum(x>y for x,y in pairs)]])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','measure','project'])
    for key in ('out','pari','capture','grid','sieve','oracle','stage','base'):
        p.add_argument(key,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    if a.action=='prepare':
        a.out.mkdir()
        prepare(a)
    else:
        time_pairs(a)

if __name__=='__main__':
    main()
