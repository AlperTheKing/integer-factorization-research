"""Prospective shortlist test at 100–104 bits on two independently generated panels."""
import argparse
from collections import Counter
import csv
import ctypes
import gzip
import json
import math
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
from unittest.mock import patch

import bench
from base_moment_oracle import KS, PRIMES
from ext_study import payload
from fill_runs_study import verify_output
from joint_holdout import GRID_SHA
from memory import run as peak_rss
from tune_study import measure, medians

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'lp104'))
from inputs import draw_candidate_prime

SEEDS = {'a':525101,'b':525137}
MODES = ('stock','combined','pair')
HINTS = ('default','balanced')
FIELDS = 'panel hint round slot arm seed id bits fallback wall_ns cpu_ns'.split()


def generate(seed):
    rows = []
    for i in range(100):
        bits = 100+i%5
        rng = random.Random(f'moment-pair:{seed}:{i}')
        while True:
            p,q=sorted((draw_candidate_prime(bits//2,rng),draw_candidate_prime((bits+1)//2,rng)))
            if p!=q and (p*q).bit_length()==bits:
                break
        rows.append((seed,i,bits,f'{p*q:x}',f'{p:x}',f'{q:x}'))
    return rows


def certify(library, panels, targets):
    numbers = {int(r[3],16) for rows in panels.values() for r in rows}
    assert len(numbers)==200
    for path in bench.STUDY.glob('**/*inputs*.tsv'):
        if path.name in targets:
            continue
        with path.open() as f:
            reader=csv.DictReader((x for x in f if not x.startswith('#')),delimiter='\t')
            if reader.fieldnames and 'n_hex' in reader.fieldnames and any(int(v['n_hex'],16) in numbers for v in reader):
                raise ValueError(f'overlap with {path}')
    lib=ctypes.CDLL(str(library))
    lib.pari_init.argtypes=[ctypes.c_size_t,ctypes.c_ulong]
    lib.strtoi.argtypes=[ctypes.c_char_p]
    lib.strtoi.restype=ctypes.c_void_p
    lib.isprime.argtypes=[ctypes.c_void_p]
    lib.isprime.restype=ctypes.c_long
    lib.pari_init(16_000_000,100_000)
    try:
        for rows in panels.values():
            for *_,n,p,q in rows:
                assert int(p,16)*int(q,16)==int(n,16)
                assert all(lib.isprime(lib.strtoi(str(int(x,16)).encode()))==1 for x in (p,q))
    finally:
        lib.pari_close()


def independent(n, size, k, prime_symbols):
    r = (n*k)%8
    a = 2**0.25
    term = {1:(1+a**3/(2-a))/2,5:(1+a*a)/2,3:(1+a)/2,7:(1+a)/2}[r]
    classic = -math.log(k)/2 + {1:2,5:1,3:0.5,7:0.5}[r]*math.log(2)
    moment = -math.log(k)/8 + math.log(term)
    slots=size-1
    for i,(p,positive) in enumerate(zip(PRIMES[1:],prime_symbols),1):
        if i>=min(300,2*size+1) and not slots:
            break
        symbol=pow(k,(p-1)//2,p)
        qr=(symbol*positive)%p
        if qr not in (0,1):
            continue
        if i<min(300,2*size+1):
            classic+=(1 if qr==0 else 2)*math.log(p)/(p-1)
        if slots:
            a=p**0.25
            moment+=math.log1p((a-1)/p if qr==0 else 2*(a-1)/(p-a))
            slots-=1
    assert not slots
    return classic,moment


def verify_traces(exe, env, panels):
    result=[]
    for tag,rows in panels.items():
        run=subprocess.run([exe],env=env,input=payload(rows).encode(),capture_output=True,check=True)
        verify_output(rows,run)
        logs={}
        for line in run.stderr.decode().splitlines():
            prefix,hex_n,size,count,leader,runner,used,status,left,right=line.split()
            n=int(hex_n,16)
            assert prefix=='PAIR' and int(count)==len(KS)==41 and n not in logs
            logs[n]=(int(size),int(leader),int(runner),int(used),int(status),float(left),float(right))
        assert len(logs)==len(rows)
        for row in rows:
            n=int(row['n_hex'],16)
            size,k1,k2,chosen,status,s1,s2=logs[n]
            symbols=[pow(n%p,(p-1)//2,p) for p in PRIMES[1:]]
            scores={k:independent(n,size,k,symbols) for k in KS}
            ranked=sorted(KS,key=lambda k:(-scores[k][0],k))
            assert ranked[:2]==[k1,k2]
            assert max(abs(scores[k1][1]-s1),abs(scores[k2][1]-s2))<1e-12
            assert chosen==min((k1,k2),key=lambda k:(-scores[k][1],k))
            assert status==(1 if chosen==k1 else 2)
            result.append((tag,row['n_hex'],row['bits'],size,k1,k2,chosen,s1,s2))
    return result


def compare(panel,hint,first,second,values):
    keys=sorted(values[first])
    assert len(keys)==100 and set(keys)==set(values[second])
    strata=[[ (values[first][k],values[second][k]) for k in keys if k[-1]==b] for b in range(100,105)]
    rng=random.Random(209447)
    ratios=[]
    for _ in range(4000):
        samples=[rng.choice(g) for g in strata for _ in g]
        x,y=map(sum,zip(*samples))
        ratios.append(x/y)
    ratios.sort()
    observed=[v for g in strata for v in g]
    x,y=map(statistics.mean,zip(*observed))
    return (panel,hint,first,second,len(keys),f'{x:.3f}',f'{y:.3f}',f'{x/y:.5f}',
            f'{ratios[99]:.5f}',f'{ratios[3899]:.5f}',sum(x>y for x,y in observed))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('step',choices=('freeze','oracle','measure','summary','memory'))
    for name in ('build','grid','pari','prefix'):
        ap.add_argument(name,type=lambda s:Path(s).resolve())
    a=ap.parse_args()
    def output(label):
        return Path(str(a.prefix)+'-'+label)
    def exe(label,hint):
        return a.build/f'{label}-{hint}'
    assert bench.sha(a.grid)==GRID_SHA
    controls=[exe(m,h) for m in MODES for h in HINTS]+[exe('observer','balanced')]
    sources=[HERE/'moment_pair.rs',HERE/'moment_pair_build.py',Path(__file__),HERE/'tune_study.py',
             HERE/'base_moment_oracle.py',HERE.parent/'lp104/inputs.py']
    freeze=dict(seeds=SEEDS,rows_per_width=20,widths=list(range(100,105)),hints=HINTS,arms=MODES,
                selection='t=1/4 top-two native KS, sorted ties by k, true finite base, exact 2-adic model',
                primary='combined/pair mean per-input median wall ratio, default, on EACH panel',
                branch='throughput only if both primary lower 95% bounds exceed 1',
                rounds='all six arm orders per panel and hint, reversed panel B',
                sources={p.name:bench.sha(p) for p in sources},artifacts={p.name:bench.sha(p) for p in controls},
                grid=GRID_SHA,pari=bench.sha(a.pari))
    if a.step=='freeze':
        with output('freeze.json').open('x') as f:
            json.dump(freeze,f,indent=2)
            f.write('\n')
        panels={tag:generate(seed) for tag,seed in SEEDS.items()}
        certify(a.pari,panels,{f'moment_pair-{tag}-inputs.tsv' for tag in SEEDS})
        for tag,rows in panels.items():
            target=output(tag+'-inputs.tsv')
            bench.write_table(target,' '.join(bench.FIELDS),rows)
            archived=HERE/f'moment_pair-{tag}-inputs.tsv'
            if archived.exists():
                assert archived.read_bytes()==target.read_bytes()
        return
    assert json.loads(output('freeze.json').read_text())==json.loads(json.dumps(freeze))
    panels={}
    for tag in SEEDS:
        with output(tag+'-inputs.tsv').open() as f:
            rows=list(csv.DictReader(f,delimiter='\t'))
        expected=generate(SEEDS[tag])
        assert [[r[k] for k in bench.FIELDS] for r in rows]==[list(map(str,r)) for r in expected]
        panels[tag]=rows
    env=dict(os.environ,TIFA_TUNING_DIR=str(a.grid.parent),OMP_NUM_THREADS='1')
    if a.step=='oracle':
        bench.write_table(output('oracle.tsv'),'panel n_hex bits base leader runner chosen leader_moment runner_moment',
                          verify_traces(exe('observer','balanced'),env,panels))
    elif a.step=='measure':
        cases,runs=[],[]
        for tag,rows in panels.items():
            for hint in HINTS if tag=='a' else HINTS[::-1]:
                order=MODES if tag=='a' else MODES[::-1]
                c,r=measure(rows,{m:(exe(m,hint),a.grid) for m in order},hint)
                assert all(x[-3]==0 for x in c)
                cases.extend((tag,*x) for x in c)
                runs.extend((tag,*x) for x in r)
        with gzip.open(output('cases.tsv.gz'),'xt') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow(FIELDS)
            w.writerows(cases)
        bench.write_table(output('runs.tsv'),'panel hint round slot arm verified fallbacks process_ns',runs)
    elif a.step=='summary':
        with gzip.open(output('cases.tsv.gz'),'rt') as f:
            rows=list(csv.DictReader(f,delimiter='\t'))
        assert len(rows)==7200
        summary=[]
        for tag in panels:
            for hint in HINTS:
                subset=[(hint,r['round'],r['slot'],r['arm'],r['seed'],r['id'],int(r['bits']),int(r['fallback']),
                         int(r['wall_ns']),int(r['cpu_ns'])) for r in rows if r['panel']==tag and r['hint']==hint]
                vals=medians(subset)
                for first,second in [('combined','pair'),('stock','pair'),('stock','combined')]:
                    summary.append(compare(tag,hint,first,second,vals))
        bench.write_table(output('summary.tsv'),'panel hint ref candidate n ref_us candidate_us ratio lo95 hi95 wins',summary)
    else:
        samples=[]
        with patch.dict(os.environ,env):
            rows=panels['a']
            data=payload(rows).encode()
            for hint in HINTS:
                for rep in range(4):
                    i=rep%len(MODES)
                    for name in MODES[i:]+MODES[:i]:
                        samples.append((hint,rep,name,len(rows),peak_rss(exe(name,hint),data,rows)))
        bench.write_table(output('rss.tsv'),'hint round arm verified peak_bytes',samples)


if __name__=='__main__':
    main()
