"""Freeze, generate, verify and time the equal-window split-wheel study."""
import argparse
from collections import defaultdict
import csv
import ctypes
import gzip
import hashlib
import json
from math import isqrt
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import tempfile
import time
import crt_bench_inputs as gen

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'results/hyper104-ext-inputs.tsv'
SEEDS=(670151,670173)
ARMS=('tifa','ascending','bsgs','rust_one','rust_two','rust_combined','rust_one_best','rust_split_best')
PAIRS=[(a,'rust_split_best') for a in ARMS if a!='rust_split_best']
PAIRS += [(a,'rust_two') for a in ('rust_one','rust_combined','bsgs')]
GRID_SHA='1343631adb817a7999b7786723111bb188d3c6eeb0cbc17d6300ccb7ef852013'
ARCHIVE_SHA='39f5a38d4b80e9045eb7a5b568989b691b31f3f6ef4f4f6334b923a4c801ea54'
MANIFEST='seed id bits n_hex p_hex q_hex panel u v target_offset'.split()
COLUMNS='panel class seed id bits n_hex round slot arm hit rescue wall_ns cpu_ns'.split()
RUNS='panel class n_hex phase round slot arm verified hits rescue table_bytes setup_wall_ns setup_cpu_ns process_wall_ns process_cpu_ns peak_rss_bytes'.split()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter='\t'))


def save(path,fields,rows):
    with path.open('x') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(fields)
        w.writerows(rows)


def generate(seeds=SEEDS):
    rows=[]
    for seed in seeds:
        for b in range(72,105):
            for j,group in enumerate(gen.PANELS):
                p,q=gen.sample(seed,b,group,seeds)
                n=p*q
                values=[seed,3*(b-72)+j,b,f'{n:x}',f'{p:x}',f'{q:x}',group,1,1,p+q-1-isqrt(4*n-1)]
                rows.append(dict(zip(MANIFEST,map(str,values))))
    return rows


def certify(panels,library):
    lib=ctypes.CDLL(str(library.resolve()))
    lib.pari_init.argtypes=[ctypes.c_size_t,ctypes.c_ulong]
    lib.strtoi.argtypes=[ctypes.c_char_p]; lib.strtoi.restype=ctypes.c_void_p
    lib.isprime.argtypes=[ctypes.c_void_p]; lib.isprime.restype=ctypes.c_long
    lib.pari_init(64<<20,500000)
    primes=set()
    try:
        seen=set()
        for rows in panels:
            for r in rows:
                n,p,q=(int(r[k],16) for k in ('n_hex','p_hex','q_hex'))
                offset=p+q-1-isqrt(4*n-1)
                if n in seen or not (p<q and p*q==n and n.bit_length()==int(r['bits']) and offset==int(r['target_offset'])):
                    raise ValueError('duplicate or invalid input')
                seen.add(n)
                if r['panel']=='close' and not 0<=offset<2**16 or r['panel']=='far' and not 2**16<=offset<2**24:
                    raise ValueError('incorrect class')
                for x in (p,q):
                    if x not in primes and lib.isprime(lib.strtoi(str(x).encode()))!=1:
                        raise ValueError('PARI rejected a factor label')
                    primes.add(x)
    finally:
        lib.pari_close()


def check_disjoint(rows,own):
    keys={r['n_hex'] for r in rows}
    if keys & {r['n_hex'] for r in generate((670051,670073))}:
        raise ValueError('replacement panel overlaps untimed first draw')
    for file in HERE.parent.rglob('*inputs*.tsv'):
        if file.resolve()==own.resolve() or file.resolve()==(HERE/'split_bench-inputs.tsv').resolve(): continue
        with file.open() as f:
            rr=csv.DictReader((s for s in f if not s.startswith('#')),delimiter='\t')
            if 'n_hex' in (rr.fieldnames or ()) and any(r['n_hex'] in keys for r in rr):
                raise ValueError(f'fresh panel overlaps {file}')


def call(exe,arm,phase,rows,env):
    with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out:
        inp.write(''.join(r['n_hex']+'\n' for r in rows).encode()); inp.seek(0)
        start=time.monotonic_ns()
        p=subprocess.Popen([exe,arm,phase],stdin=inp,stdout=out,env=env)
        _,status,usage=os.wait4(p.pid,0); p.returncode=os.waitstatus_to_exitcode(status)
        elapsed=time.monotonic_ns()-start
        if p.returncode: raise RuntimeError(f'{arm} failed: {p.returncode}')
        out.seek(0); output=out.read().decode().splitlines()
    marker,table,sw,sc=output[0].split('\t')
    if marker!='setup': raise ValueError('missing setup accounting')
    observations=[]
    for line,r in zip(output[1:],rows,strict=True):
        n,p,q,hit,rescue,wall,cpu=line.split('\t')
        if (n,p,q)!=(r['n_hex'],r['p_hex'],r['q_hex']) or int(rescue) not in (0,1):
            raise ValueError(('unverified result',arm,r['n_hex']))
        if int(wall)<=0 or int(cpu)<0:raise ValueError(('invalid clock reading',arm,r['n_hex'],wall,cpu))
        length=0 if arm=='tifa' else (2**16 if arm=='ascending' else 2**24)
        if int(hit)!=int(int(r['target_offset'])<length):
            raise ValueError(('factor-sum coverage disagreement',arm,r))
        observations.append((int(hit),int(rescue),int(wall),int(cpu)))
    stats=[len(rows),sum(v[0] for v in observations),sum(v[1] for v in observations),
           int(table),int(sw),int(sc),elapsed,round((usage.ru_utime+usage.ru_stime)*1e9),
           usage.ru_maxrss*(1 if sys.platform=='darwin' else 1024)]
    return observations,stats


def summarize(cases):
    data=defaultdict(lambda:defaultdict(list))
    for dataset,group,seed,i,b,n,rep,slot,arm,hit,rescue,wall,cpu in cases:
        data[dataset,group,arm][int(b),n].append(wall)
    for dataset in ('previous','fresh'):
        for group in gen.PANELS:
            def values(arm):
                return {key:statistics.median(v)/1000 for key,v in data[dataset,group,arm].items()}
            for competitor,candidate in PAIRS:
                cand=values(candidate)
                other=values(competitor)
                strata=[[(other[k],cand[k]) for k in sorted(cand) if k[0]==b] for b in range(72,105)]
                if any(len(s)!=2 for s in strata): raise ValueError('incomplete width')
                allv=[r for s in strata for r in s]
                x,y=map(statistics.mean,zip(*allv))
                rng=random.Random(214731)
                ratios=[]
                for _ in range(4000):
                    a,b=map(sum,zip(*(rng.choice(s) for s in strata for _ in s)))
                    ratios.append(a/b)
                ratios.sort()
                yield [dataset,group,competitor,candidate,len(allv),f'{x:.3f}',f'{y:.3f}',
                       f'{x/y:.5f}',f'{ratios[99]:.5f}',f'{ratios[3899]:.5f}',sum(a>b for a,b in allv)]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['freeze','generate','run'])
    for name in ('binary','rust','archive','grid','pari','prefix'): p.add_argument(name,type=Path)
    a=p.parse_args()
    def out(s):return Path(str(a.prefix)+'-'+s)
    def pins():
        sources=[HERE/x for x in ('split_bench_protocol.md','split_bench.c','split_bench.py','split_bench_report.py','split_build.py',
                                  'bsgs.c','stage.c','bsgs.h','stage.h','crt_bench_inputs.py','bench_inputs.py')]
        sources.extend([HERE.parent/'lp104/inputs.py',a.rust])
        return dict(files={x.name:sha(x) for x in sources},binary=sha(a.binary),grid=sha(a.grid),
                    archive=sha(a.archive),old=sha(OLD),pari=sha(a.pari),seeds=list(SEEDS),arms=list(ARMS))
    frozen=pins()
    build=json.loads((a.binary.parent/'build.json').read_text())
    expected={k:frozen['files'][k] for k in ('split_build.py','split_bench.c','bsgs.c','bsgs.h','stage.c','stage.h',a.rust.name)}
    expected[a.archive.name]=frozen['archive']
    if expected!=build['sources'] or frozen['binary']!=build['binary']:
        raise ValueError('binary build inputs differ from the sources being frozen')
    frozen['build_tools']={k:build[k] for k in ('rustc','clang')}
    if frozen['grid']!=GRID_SHA or a.grid.name!='siqs.tuning' or frozen['archive']!=ARCHIVE_SHA:
        raise ValueError('unexpected expanded TIFA archive or narrow grid')
    if a.action=='freeze':
        with out('freeze.json').open('x') as f:f.write(json.dumps(frozen,indent=2)+'\n')
        return
    if json.loads(out('freeze.json').read_text())!=frozen:raise ValueError('protocol changed')
    previous=read(OLD);fresh=generate()
    if len(previous)!=198 or len(fresh)!=198: raise ValueError('incomplete panel')
    check_disjoint(fresh,out('inputs.tsv'))
    certify((previous,fresh),a.pari)
    if a.action=='generate':
        save(out('inputs.tsv'),MANIFEST,([r[k] for k in MANIFEST] for r in fresh))
        return
    if read(out('inputs.tsv'))!=fresh: raise ValueError('frozen inputs disagree')
    cases,runs=[],[]
    exe=a.binary.resolve()
    env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(a.grid.resolve().parent))
    rotations=[ARMS[i:]+ARMS[:i] for i in range(len(ARMS))]
    for dataset,panel in [('previous',previous),('fresh',fresh)]:
        for rep,order in enumerate(rotations+[a[::-1] for a in rotations]):
            rows=panel[::-1] if rep%2 else panel[:]
            shift=47*rep%len(rows); rows=rows[shift:]+rows[:shift]
            for slot,arm in enumerate(order):
                obs,info=call(exe,arm,'warm',rows,env)
                runs.append([dataset,'all','*','warm',rep,slot,arm,*info])
                for r,measures in zip(rows,obs,strict=True):
                    cases.append([dataset,r['panel'],r['seed'],r['id'],r['bits'],r['n_hex'],rep,slot,arm,*measures])
    for rep,order in enumerate(rotations):
        for row in (r for r in fresh if int(r['bits']) in (72,88,104)):
            for slot,arm in enumerate(order):
                _,info=call(exe,arm,'cold',[row],env)
                runs.append(['fresh',row['panel'],row['n_hex'],'cold',rep,slot,arm,*info])
    arm_count=len(ARMS)
    if pins()!={k:v for k,v in frozen.items() if k!='build_tools'} or len(cases)!=792*arm_count**2 or len(runs)!=22*arm_count**2:
        raise ValueError('incomplete or modified run')
    with gzip.open(out('cases.tsv.gz'),'xt') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n'); w.writerow(COLUMNS); w.writerows(cases)
    save(out('runs.tsv'),RUNS,runs)
    save(out('summary.tsv'),'panel class reference candidate inputs reference_us candidate_us reference_div_candidate ci_low ci_high candidate_wins'.split(),summarize(cases))


if __name__=='__main__':
    main()
