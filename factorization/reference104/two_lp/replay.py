"""Replay the complete two large-prime resolver on exact recorded residuals."""
from collections import Counter, defaultdict
import csv
import ctypes as c
import gzip
import hashlib
import io
import json
from math import isqrt
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
from native_build import HERE, sha
from replay_build import A4, OUT

FLINT = Path('/private/tmp/asal-flint-dev/prefix/lib/libflint.25.0.dylib')
TRACE = Path('/private/tmp/qs-twolp-capture/final20/capture_rows.tsv.gz')
KEYS = 'elapsed_ns attempts squares rational ecm siqs rejected fail'.split()
U = c.c_uint64
UP = c.POINTER(U)


def save(name, rows):
    path = HERE/name
    with path.open('wb') as raw:
        stream = gzip.GzipFile(fileobj=raw, mode='wb', mtime=0) if name.endswith('.gz') else raw
        with io.TextIOWrapper(stream, encoding='utf-8', newline='') as text:
            w = csv.DictWriter(text,list(rows[0]),delimiter='\t',lineterminator='\n')
            w.writeheader()
            w.writerows(rows)


def prepare(path):
    test = c.CDLL(str(FLINT)).n_is_prime
    test.argtypes = [c.c_ulong]
    test.restype = c.c_int
    groups = defaultdict(Counter)
    candidates = []
    with gzip.open(path, 'rt') as source:
        header = next(source).rstrip().split('\t')
        index = {key:header.index(key) for key in
                 'bits seed index n_hex seq rest_hex fb_max L R outcome lp1 lp2'.split()}
        for line in source:
            s = line.split('\t',len(header)-1)
            if s[index['index']] != '0':
                continue
            bits, seed = int(s[index['bits']]), int(s[index['seed']])
            g = groups[bits,seed]
            g['evaluations'] += 1
            n = int(s[index['rest_hex']],16)
            pmax, limit, bound = (int(s[index[key]]) for key in ('fb_max','L','R'))
            assert pmax*limit == bound
            a, b = int(s[index['lp1']]), int(s[index['lp2']])
            status = int(s[index['outcome']])
            if not pmax*pmax <= n <= bound:
                g['outside_split_range'] += 1
                continue
            if status == 1:
                assert pmax<a<=b<=limit and a*b==n and test(a) and test(b)
                g['accepted_composites'] += 1
            elif test(n):
                g['rejected_prime_in_range'] += 1
                continue
            else:
                g['rejected_composites'] += 1
                # Record an independent proper split, even if policy rejects it.
                f = next((j for j in range(2,isqrt(n)+1) if n%j==0),0)
                assert 1<f<n and n%f==0
                a,b = f,n//f
            candidates.append(dict(bits=bits,seed=seed,n_hex=s[index['n_hex']],seq=s[index['seq']],
                                   residual=n,P=pmax,L=limit,R=bound,outcome=status,
                                   factor_a=a,factor_b=b))
    assert len(groups)==10 and all(g['evaluations']==sum(g[key] for key in (
            'outside_split_range','accepted_composites','rejected_prime_in_range','rejected_composites'))
            for g in groups.values())
    save('replay-inputs.tsv.gz',candidates)
    save('replay-selection.tsv', [dict(bits=b,seed=s,**{k:g[k] for k in
         'evaluations outside_split_range accepted_composites rejected_prime_in_range rejected_composites'.split()})
         for (b,s),g in sorted(groups.items())])
    (HERE/'replay-input-pins.json').write_text(json.dumps(dict(source=sha(path),flint=sha(FLINT),
                    corpus=sha(HERE/'replay-inputs.tsv.gz')),indent=2)+'\n')
    print('Stored',len(candidates),'eligible composite residuals in',len(groups),'streams',flush=True)


def load():
    cases = defaultdict(list)
    with gzip.open(HERE/'replay-inputs.tsv.gz','rt') as stream:
        for row in csv.DictReader(stream,delimiter='\t'):
            cases[int(row['bits']),int(row['seed'])].append(row)
    assert len(cases)==10
    return cases


def call(fn, rows, measure, data=None):
    r=rows[0]
    if data is None:
        data=(U*len(rows))(*(int(row['residual']) for row in rows))
    output=(U*(3*len(rows)))()
    stats=(U*8)()
    assert fn(data,len(rows),int(r['bits']),int(r['P']),int(r['L']),int(r['R']),
              output,stats,measure)==1
    for i,row in enumerate(rows):
        status=int(row['outcome'])
        expected=[status,int(row['factor_a']),int(row['factor_b'])] if status==1 else [status,0,0]
        assert list(output[3*i:3*i+3]) == expected,(row,output[3*i:3*i+3])
    return dict(zip(KEYS,stats))


def run(measure):
    builds=json.loads((HERE/'replay-build.json').read_text())
    funcs={}
    for name in ('two','rational'):
        library=OUT/name/'replay.dylib'
        assert sha(library)==builds[name]['digest']
        fn=c.CDLL(str(library)).replay_resolve
        fn.argtypes=[UP,c.c_size_t,c.c_uint32,c.c_uint32,U,U,UP,UP,c.c_int]
        fn.restype=c.c_int
        funcs[name]=fn
    results=[]
    cases=load()
    for key, rows in cases.items():
        for fn in funcs.values():
            stats=call(fn,rows[:24],False)
            assert stats['elapsed_ns']==0
    if not measure:
        return
    data={key:(U*len(rows))(*(int(r['residual']) for r in rows)) for key,rows in cases.items()}
    for rep in range(7):
        keys=sorted(cases)
        keys=keys[rep:]+keys[:rep]
        for key in keys:
            rows=cases[key]
            for name in (('two','rational') if (rep+sorted(cases).index(key))%2==0 else ('rational','two')):
                s=call(funcs[name],rows,True,data[key])
                results.append(dict(bits=key[0],seed=key[1],rep=rep,mode=name,count=len(rows),**s))
    save('replay-times.tsv',results)
    out=[]
    for key in sorted(cases):
        r=[e for e in results if (e['bits'],e['seed'])==key]
        pair={}
        for name in funcs:
            s=[x for x in r if x['mode']==name]
            assert len(s)==7 and all(len({x[k] for x in s})==1 for k in ['count',*KEYS[1:]])
            pair[name]=median(x['elapsed_ns'] for x in s)
        res=next(x for x in r if x['mode']=='rational')
        out.append(dict(bits=key[0],seed=key[1],count=res['count'],two_ns=pair['two'],
                        rational_ns=pair['rational'],ratio=round(pair['rational']/pair['two'],5),
                        **{k:res[k] for k in KEYS[1:]}))
    save('replay-summary.tsv',out)
    print('Timed',len(results),'paired-arm measurements across',len(cases),'streams',flush=True)


def profile():
    with (HERE.parent/'sieve_norm/inputs.tsv').open() as file:
        data=list(csv.DictReader(file,delimiter='\t'))
    rows=[next(r for r in data if int(r['bits'])==bits and r['group']=='balanced' and r['index']=='0')
          for bits in (144,168,192)]
    bin=OUT/'two/profile'
    assert sha(bin)==json.loads((HERE/'replay-build.json').read_text())['profile']['digest']
    result=subprocess.run([bin,'1',A4],input=''.join(r['n_hex']+'\n' for r in rows),
                          capture_output=True,text=True,check=True,timeout=90).stdout
    out=[]
    for row,part in zip(rows,result.split('BEGIN ')[1:],strict=True):
        assert part.startswith(row['n_hex']+'\n')
        p,q,ps,qs=re.search(r'END (\w+) (\w+) (\d+) (\d+)',part).groups()
        assert (p,q)==(row['p_hex'],row['q_hex']) and {ps,qs}=={'2'}
        wall=float(re.search(r'timing  total ([.\d]+) s',part)[1])
        split,calls=re.search(r'timing  cofactor splitter sum ([.\d]+) s \((\d+) calls\)',part).groups()
        primality=float(re.search(r'timing  cofactor primality sum ([.\d]+) s',part)[1])
        share=float(split)/wall
        out.append(dict(bits=row['bits'],n_hex=row['n_hex'],p_hex=p,q_hex=q,p_a4=ps,q_a4=qs,
                        solver_wall_s=wall,splitter_s=split,split_attempts=calls,
                        primality_s=primality,splitter_wall_pct=100*share,
                        amdahl_ceiling=1/(1-share)))
    save('replay-profile.tsv',out)
    (HERE/'replay-profile.txt.gz').write_bytes(gzip.compress(result.encode(),mtime=0))
    print(out,flush=True)


if __name__=='__main__':
    command=sys.argv[1]
    if command=='prepare': prepare(Path(sys.argv[2]) if len(sys.argv)>2 else TRACE)
    elif command in ('test','time'): run(command=='time')
    elif command=='profile': profile()
    else: raise SystemExit('prepare [capture_rows.tsv.gz] | test | time | profile')
