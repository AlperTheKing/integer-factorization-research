"""Replicate the frozen 156-bit switch against mainline msiqs within one resident process."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
import os
from pathlib import Path
import random
import statistics
import subprocess

from sieve_switch import HERE, WIDTHS, bench, write, table, Cert
from tail_build import one


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('freeze','measure','summary'))
    for k in ('wide','build','first','pari','out'):
        ap.add_argument(k,type=lambda v:Path(v).resolve())
    a=ap.parse_args()
    dest=lambda name:a.out/('sieve_switch-repeat-'+name)
    exe=a.out/'resident'
    if a.action=='freeze':
        a.out.mkdir()
        config=a.first/'sieve_switch-route.cfg'
        assert config.read_text()=='0 1\n156 2\n'
        code=(a.build/'service.c').read_text()
        code=one(code,'char hex[200];','char hex[200], policy;')
        code=one(code,'sscanf(line,"%199s %c",hex,&extra)!=1','sscanf(line," %c %199s %c",&policy,hex,&extra)!=2 || (policy!=\'M\' && policy!=\'R\')')
        code=one(code,'unsigned arm=hybrid?range_route(mpz_sizeinbase(n,2),starts,choices,used):fixed;',
                "unsigned arm=(policy=='R')?range_route(mpz_sizeinbase(n,2),starts,choices,used):2;")
        cfile=a.out/'resident.c';cfile.write_text(code)
        commands=json.loads((a.wide/'build.json').read_text())['commands']
        args=next(list(c) for c in commands if c[-1].endswith('/runner'))
        i=next(i for i,s in enumerate(args) if s.endswith('/hybrid_range_service.c'))
        args[i]=str(cfile);args[-1]=str(exe)
        subprocess.run(args,check=True)
        seeds=(815209,815221)
        sha=bench.sha
        pin=dict(cut=156,widths=WIDTHS,seeds=seeds,rounds=4,config=sha(config),exe=sha(exe),source=sha(Path(__file__)),
                 first=sha(a.first/'sieve_switch-inputs.tsv'),direct='M: mainline; R: frozen selector; four rounds, within-input order balanced twice each',
                 libs={k:sha(a.build/(k+'.dylib')) for k in ('sieve','mainline')})
        dest('freeze.json').write_text(json.dumps(pin,indent=2)+'\n')
        cert=Cert(a.pari);rows=[]
        for seed in seeds:
            for w in WIDTHS:
                for i in range(4):
                    rng=random.Random(f'resident-full:{seed}:{w}:{i}')
                    def prime():
                        while True:
                            x=(1<<(w//2-1))|rng.getrandbits(w//2-1)|1
                            if cert.prime(x):return x
                    while True:
                        p,q=sorted((prime(),prime()));n=p*q
                        if p!=q and n.bit_length()==w:break
                    rows.append(dict(seed=seed,id=i,bits=w,n_hex=f'{n:x}',p_hex=f'{p:x}',q_hex=f'{q:x}'))
        cert.close()
        seen={r['n_hex'] for r in rows};assert len(seen)==len(rows)==64
        for old in [a.first/'sieve_switch-inputs.tsv',a.first/'sieve_switch-training-inputs.tsv',*HERE.parent.glob('**/*inputs*.tsv')]:
            if old.name=='sieve_switch-repeat-inputs.tsv':continue
            with old.open() as f:
                rs=csv.DictReader((s for s in f if not s.startswith('#')),delimiter='\t')
                if rs.fieldnames and 'n_hex' in rs.fieldnames:assert all(r['n_hex'].lower().removeprefix('0x') not in seen for r in rs),old
        write(dest('inputs.tsv'),rows)
        return
    pin=json.loads(dest('freeze.json').read_text())
    assert pin['source']==bench.sha(Path(__file__)) and pin['exe']==bench.sha(exe)
    assert all(v==bench.sha(a.build/(k+'.dylib')) for k,v in pin['libs'].items())
    if a.action=='measure':
        rows=table(dest('inputs.tsv'));manifest=[]
        order={r['n_hex']:t%2 for t,r in enumerate(random.Random(878315).sample(rows,len(rows)))}
        for rep in range(4):
            for r in random.Random(87631+rep).sample(rows,len(rows)):
                modes='MR' if (order[r['n_hex']]+rep)%2==0 else 'RM'
                for slot,m in enumerate(modes):manifest.append((rep,slot,m,r))
        data=''.join(m+' '+r['n_hex']+'\n' for rep,slot,m,r in manifest)
        env=dict(os.environ,TIFA_TUNING_DIR=str(a.build/'empty'),OMP_NUM_THREADS='1')
        rr=subprocess.run([exe,a.build,'hybrid',a.first/'sieve_switch-route.cfg'],input=data,text=True,capture_output=True,env=env,check=True,timeout=160)
        obs=[]
        for (rep,slot,m,r),line in zip(manifest,rr.stdout.splitlines(),strict=True):
            n,e,p,q,fb,ns=line.split()
            assert [n,p,q,fb]==[r['n_hex'],r['p_hex'],r['q_hex'],'0']
            assert e==('sieve' if m=='R' and int(r['bits'])<156 else 'mainline')
            obs.append(dict(rep=rep,slot=slot,policy=m,bits=r['bits'],n_hex=n,route=e,p_hex=p,q_hex=q,wall_ns=int(ns)))
        write(dest('calls.tsv.gz'),obs)
        return
    obs=defaultdict(list)
    with gzip.open(dest('calls.tsv.gz'),'rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            obs[int(r['bits']),r['n_hex'],r['policy']].append(int(r['wall_ns']))
    assert all(len(v)==4 for v in obs.values())
    med={k:statistics.median(v)/1000 for k,v in obs.items()}
    result=[]
    for label,ws in [(str(w),[w]) for w in WIDTHS]+[('low',[w for w in WIDTHS if w<156]),('identical',[w for w in WIDTHS if w>=156]),('all',WIDTHS)]:
        gs=[[(t,med[b,n,'R']) for (b,n,m),t in med.items() if b==w and m=='M'] for w in ws]
        assert all(len(g)==8 for g in gs)
        pairs=sum(gs,[]);x,y=map(statistics.mean,zip(*pairs))
        rng=random.Random(812039);boot=[]
        for _ in range(4000):
            a1,b1=map(sum,zip(*(r for g in gs for r in rng.choices(g,k=len(g)))))
            boot.append(a1/b1)
        boot.sort()
        result.append(dict(bits=label,n=len(pairs),main_us=round(x,3),hybrid_us=round(y,3),
                           speed=round(x/y,6),lo95=round(boot[100],6),hi95=round(boot[3899],6)))
    write(dest('summary.tsv'),result)

if __name__=='__main__':main()
