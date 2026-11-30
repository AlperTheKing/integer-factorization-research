"""Replay the frozen 156-bit route and three fixed engines inside one process."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
import os
from pathlib import Path
import random
import shutil
import statistics
import subprocess
import tempfile

from sieve_switch import WIDTHS, bench, write, table
from tail_build import one

ARMS=('sieve','mainline','embedded','hybrid')
CODES=dict(zip(ARMS,'SMER'))
LATIN=((0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1))
FIELDS=('n_hex','route','p_hex','q_hex','fallback','wall_ns')

def path(a,tag): return a.out/('sieve_dispatch-'+tag)

def build(a):
    a.out.mkdir()
    (a.out/'empty').mkdir()
    freeze=json.loads((a.second/'sieve_switch-repeat-freeze.json').read_text())
    libraries={k:(a.wide if k=='embedded' else a.package)/(k+'.dylib') for k in ARMS[:3]}
    for k,v in libraries.items():
        sha=bench.sha(v)
        if k in freeze['libs']: assert freeze['libs'][k]==sha
        shutil.copy2(v,a.out/v.name)
    cfg=a.first/'sieve_switch-route.cfg'
    assert cfg.read_text()=='0 1\n156 2\n' and bench.sha(cfg)==freeze['config']
    shutil.copyfile(cfg,a.out/'route.cfg')
    src=(a.package/'service.c').read_text().replace('"mainline","unused"','"mainline","embedded"')
    assert '"embedded"' in src
    commands=json.loads((a.wide/'build.json').read_text())['commands']
    args=next(list(cmd) for cmd in commands if cmd[-1].endswith('/runner'))
    idx=next(i for i,v in enumerate(args) if v.endswith('/hybrid_range_service.c'))
    for name in ('runner','resident'):
        code=src
        if name=='resident':
            code=one(code,'int load[4]={0};','int load[4]={0,1,1,1};')
            code=one(code,'char hex[200];','char hex[200], policy;')
            code=one(code,'sscanf(line,"%199s %c",hex,&extra)!=1','sscanf(line," %c %199s %c",&policy,hex,&extra)!=2 || !strchr("SMER",policy)')
            code=one(code,'unsigned arm=hybrid?range_route(mpz_sizeinbase(n,2),starts,choices,used):fixed;',
                     "unsigned arm=policy=='R' ? range_route(mpz_sizeinbase(n,2),starts,choices,used) : (policy=='M' ? 2 : policy=='E' ? 3 : 1);")
        file=a.out/(name+'.c');file.write_text(code)
        args[idx]=str(file);args[-1]=str(a.out/name);subprocess.run(args,check=True)
    cases=table(a.second/'sieve_switch-repeat-inputs.tsv')
    assert len(cases)==len(set(r['n_hex'] for r in cases))==64 and all(sum(int(r['bits'])==w for r in cases)==8 for w in WIDTHS)
    meta=dict(route=bench.sha(cfg),panel=bench.sha(a.second/'sieve_switch-repeat-inputs.tsv'),weights=bench.sha(a.first/'sieve_switch-fit.tsv'),
        source=bench.sha(Path(__file__)),rounds=4,order='four Williams orders, input-balanced positions and preceding modes, no retuning',
        latin=LATIN,widths=WIDTHS,labels=CODES,libs={k:bench.sha(v) for k,v in libraries.items()},programs={k:bench.sha(a.out/k) for k in ('runner','resident')})
    path(a,'freeze.json').write_text(json.dumps(meta,indent=2)+'\n')

def validate(a):
    pin=json.loads(path(a,'freeze.json').read_text())
    assert pin['source']==bench.sha(Path(__file__))
    assert pin['panel']==bench.sha(a.second/'sieve_switch-repeat-inputs.tsv')
    assert pin['route']==bench.sha(a.out/'route.cfg')==bench.sha(a.first/'sieve_switch-route.cfg')
    assert pin['weights']==bench.sha(a.first/'sieve_switch-fit.tsv')
    assert all(h==bench.sha(a.out/k) for k,h in pin['programs'].items())
    assert all(h==bench.sha(a.out/(k+'.dylib')) for k,h in pin['libs'].items())
    assert not list((a.out/'empty').iterdir())
    return table(a.second/'sieve_switch-repeat-inputs.tsv')

def command(a,executable,mode):
    return [a.out/executable,a.out,mode,a.out/'route.cfg']
def env(a):
    return dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(a.out/'empty'))
def parse(line,row,arm):
    result=dict(zip(FIELDS,line.split(),strict=True))
    assert all(result[k]==row[k] for k in ('p_hex','q_hex','n_hex'))
    assert (int(result['p_hex'],16)*int(result['q_hex'],16))==int(row['n_hex'],16)
    assert (result['route']==(('sieve' if int(row['bits'])<156 else 'mainline') if arm=='hybrid' else arm))
    assert result['fallback'] in ('0','1') and int(result['wall_ns'])>0
    return result

def measure(a,cases):
    offsets={r['n_hex']:i%4 for i,r in enumerate(random.Random(815333).sample(cases,len(cases)))}
    seq=[]
    for rep in range(4):
        for r in random.Random(815317+rep).sample(cases,len(cases)):
            for slot,i in enumerate(LATIN[(rep+offsets[r['n_hex']])%4]):seq.append((rep,slot,ARMS[i],r))
    data=''.join(CODES[arm]+' '+r['n_hex']+'\n' for _,_,arm,r in seq)
    exe=command(a,'resident','hybrid')
    proc=subprocess.run(exe,input=data,text=True,capture_output=True,check=True,env=env(a),timeout=240)
    assert not proc.stderr
    output=[]
    for (rep,slot,arm,r),line in zip(seq,proc.stdout.splitlines(),strict=True):
        output.append(dict(rep=rep,slot=slot,arm=arm,bits=r['bits'],**parse(line,r,arm)))
    write(path(a,'calls.tsv.gz'),output)

def summary(a):
    with gzip.open(path(a,'calls.tsv.gz'),'rt') as f:obs=list(csv.DictReader(f,delimiter='\t'))
    terms=defaultdict(list)
    for r in obs:terms[int(r['bits']),r['n_hex'],r['arm']].append(int(r['wall_ns'])/1000)
    assert len(terms)==256 and all(len(v)==4 for v in terms.values())
    med={k:statistics.median(v) for k,v in terms.items()}
    result=[]
    for tag,ws in [(str(w),[w]) for w in WIDTHS]+[('low',[w for w in WIDTHS if w<156]),('high',[w for w in WIDTHS if w>=156]),('all',WIDTHS)]:
        groups=[[(b,n) for b,n,arm in terms if arm=='hybrid' and b==w] for w in ws]
        ns=sum(groups,[])
        for arm in ARMS[:3]:
            vals=[(med[b,n,arm],med[b,n,'hybrid']) for b,n in ns]
            x,y=map(statistics.mean,zip(*vals))
            rng=random.Random(815309);ratios=[]
            for _ in range(4000):
                sample=[k for g in groups for k in rng.choices(g,k=len(g))]
                ratios.append(sum(med[b,n,arm] for b,n in sample)/sum(med[b,n,'hybrid'] for b,n in sample))
            ratios.sort()
            result.append(dict(bits=tag,n=len(ns),reference=arm,control_us=round(x,3),hybrid_us=round(y,3),speed=x/y,low95=ratios[100],high95=ratios[3899],wins=sum(c>h for c,h in vals)))
    write(path(a,'summary.tsv'),result)

def rss(a,cases):
    # Same complete 64-number panel per child, including the largest case.
    result=[]
    for rep in range(3):
        seq=random.Random(815399+rep).sample(cases,len(cases))
        order=ARMS[rep:]+ARMS[:rep]
        for arm in order:
            with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out:
                inp.write(''.join(r['n_hex']+'\n' for r in seq).encode());inp.seek(0)
                child=subprocess.Popen(command(a,'runner',arm),stdin=inp,stdout=out,env=env(a))
                _,status,stats=os.wait4(child.pid,0);child.returncode=os.waitstatus_to_exitcode(status)
                assert child.returncode==0;out.seek(0)
                rows=[parse(line.decode(),r,arm) for line,r in zip(out,seq,strict=True)]
            result.append(dict(rep=rep,arm=arm,checked=len(rows),fallbacks=sum(int(r['fallback']) for r in rows),peak_process_bytes=stats.ru_maxrss))
    write(path(a,'rss.tsv'),result)

def arguments(actions):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=actions)
    for name in ('wide','package','first','second','out'):p.add_argument(name,type=lambda x:Path(x).resolve())
    return p.parse_args()

if __name__=='__main__':
    a=arguments(('freeze','measure','summary','rss'))
    if a.action=='freeze':build(a)
    else:
        cases=validate(a)
        if a.action=='measure':measure(a,cases)
        elif a.action=='summary':summary(a)
        else:rss(a,cases)
