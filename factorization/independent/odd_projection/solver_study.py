"""Build, freeze and run the bounded odd-projection factoring service."""
import argparse
from collections import defaultdict
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import statistics as st
import subprocess
import tempfile
HERE=Path(__file__).resolve().parent
ARMS=(0,1,63,45045)
ORDERS=((0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1))
FIELDS='exponent n_hex p_hex q_hex wall_ns split positions rows labels merges deps'.split()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(path,rows):
    opener=gzip.open if path.suffix=='.gz' else open
    with opener(path,'wt') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(rows)

def read(path):
    opener=gzip.open if path.suffix=='.gz' else open
    with opener(path,'rt') as f:return list(csv.DictReader(f,delimiter='\t'))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('build','freeze','run','rss','summary'))
    for key in ('wide','grid','out'):
        ap.add_argument(key,type=lambda s:Path(s).resolve())
    a=ap.parse_args()
    out=lambda name:a.out/('solver-'+name)
    runner=a.out/'runner'
    if a.action=='build':
        a.out.mkdir()
        rust=['rustc','--edition=2021','-C','opt-level=3','-C','target-cpu=generic','-C','no-vectorize-loops','-C','no-vectorize-slp']
        test=a.out/'test'
        subprocess.run(rust+['--test',HERE/'solver.rs','-o',test],check=True)
        subprocess.run([test],check=True)
        archive=a.out/'libprobe.a'
        subprocess.run(rust+['-C','panic=abort','--crate-type=staticlib',HERE/'solver.rs','-o',archive],check=True)
        commands=json.loads((a.wide/'build.json').read_text())['commands']
        cmd=list(next(c for c in commands if c[-1].endswith('/runner')))
        idx=next(i for i,x in enumerate(cmd) if x.endswith('hybrid_range_service.c'))
        cmd[idx:idx+2]=[str(HERE/'solver.c'),str(archive)]
        cmd[-1]=str(runner);subprocess.run(cmd,check=True)
        return
    inputs=HERE.parent.parent/'reference104/matched_new-inputs.tsv'
    ref=a.wide/'combined.dylib'
    pin=dict(arms=ARMS,orders=ORDERS,sample='two lowest (seed,id) at each width 72..104 from archived input table',
             positions='4 multipliers 1,3,5,190; 512 coordinates on each side of ceil(sqrt(kN)); all rows included',
             iterations='four repetitions for each input, one of each Williams order; order shifted across cases, inputs shuffled each round; paired means of medians',
             hashes={p.name:sha(p) for p in [inputs,ref,a.grid,runner,HERE/'solver.c',HERE/'solver.rs',Path(__file__)]})
    rows=read(inputs)
    cases=[]; warm=[]
    for w in range(72,105):
        choices=sorted((r for r in rows if int(r['bits'])==w),key=lambda r:(int(r['seed']),int(r['id'])))
        assert len(choices)==4
        cases.extend(choices[:2])
        if w in (72,88,104):warm.append(choices[2])
    assert len({r['n_hex'] for r in cases})==66
    if a.action=='freeze':
        out('freeze.json').write_text(json.dumps(pin,indent=2)+'\n')
        write(out('inputs.tsv'),cases)
        return
    assert json.loads(out('freeze.json').read_text())==json.loads(json.dumps(pin))
    env=dict(os.environ,TIFA_TUNING_DIR=str(a.grid.parent),OMP_NUM_THREADS='1')
    if a.action=='run':
        seq=[(-1,0,m,r) for r in warm for m in ARMS]
        for rep in range(4):
            for j in random.Random(190271+rep).sample(range(len(cases)),len(cases)):
                seq.extend((rep,pos,ARMS[i],cases[j]) for pos,i in enumerate(ORDERS[(j+rep)%4]))
        data=''.join(f"{m} {r['n_hex']}\n" for rep,pos,m,r in seq)
        run=subprocess.run([runner,ref],input=data,capture_output=True,text=True,env=env,check=True)
        assert not run.stderr
        obs=[]
        for (rep,pos,m,refrow),line in zip(seq,run.stdout.splitlines(),strict=True):
            d=dict(zip(FIELDS,line.split(),strict=True))
            assert int(d['exponent'])==m and all(d[k]==refrow[k] for k in ('n_hex','p_hex','q_hex'))
            if m>0:assert d['positions']=='4096'
            if rep>=0:obs.append(dict(rep=rep,slot=pos,bits=refrow['bits'],**d))
        write(out('calls.tsv.gz'),obs)
        return
    if a.action=='rss':
        result=[]
        for rep in range(3):
            for m in ARMS:
                with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as dest:
                    inp.write(''.join(f"{m} {r['n_hex']}\n" for r in cases).encode());inp.seek(0)
                    child=subprocess.Popen([runner,ref],stdin=inp,stdout=dest,stderr=subprocess.PIPE,env=env)
                    _,status,res=os.wait4(child.pid,0);child.returncode=os.waitstatus_to_exitcode(status)
                    assert not child.stderr.read() and child.returncode==0;child.stderr.close()
                    dest.seek(0)
                    for r,line in zip(cases,dest.read().decode().splitlines(),strict=True):
                        d=dict(zip(FIELDS,line.split(),strict=True))
                        assert all(d[k]==r[k] for k in ('n_hex','p_hex','q_hex'))
                result.append(dict(rep=rep,exponent=m,peak_process_bytes=res.ru_maxrss))
        write(out('rss.tsv'),result)
        return
    raw=read(out('calls.tsv.gz'))
    by=defaultdict(list)
    for r in raw:by[int(r['exponent']),r['n_hex']].append(r)
    assert len(by)==4*66 and all(len(v)==4 for v in by.values())
    perf={k:st.median(int(t['wall_ns']) for t in v) for k,v in by.items()}
    for k,v in by.items():
        for fld in ('split','positions','rows','labels','merges','deps'):
            assert len({r[fld] for r in v})==1
    result=[]
    for m in ARMS:
        g=[by[m,r['n_hex']][0] for r in cases]
        t=sum(perf[m,r['n_hex']] for r in g)
        speed=sum(perf[0,r['n_hex']] for r in g)/t
        groups=[[r['n_hex'] for r in g if int(r['bits'])==b] for b in range(72,105)]
        rng=random.Random(104777)
        ratios=[]
        for _ in range(3000):
            s=[n for group in groups for n in rng.choices(group,k=2)]
            ratios.append(sum(perf[0,n] for n in s)/sum(perf[m,n] for n in s))
        ratios.sort()
        result.append(dict(exponent=m,inputs=len(g),mean_us=round(t/len(g)/1000,3),
                           direct_div=round(speed,6),lo95=round(ratios[75],6),hi95=round(ratios[2924],6),
                           **{k:sum(int(r[k]) for r in g) for k in ('positions','rows','labels','merges','deps','split')}))
    write(out('summary.tsv'),result)

if __name__=='__main__':main()
