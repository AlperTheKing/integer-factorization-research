"""Generate a fresh 192-bit routing panel and measure complete, A4-checked responses."""
import argparse
import json
import os
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
from panel import Cert, PARI, draw_candidate_prime
from providers_audit import selector
sys.path.insert(0,str(HERE.parent))
from wider_sign.study import A4, REF, measure, read, save, sha

SEEDS=(1178011,1178027)
ARMS=('route','balanced3','balanced0','general0','msiqs')
GROUPS=('unconditional','negative','third')


def generate(args):
    choose=selector(args.selector)
    used={r['n_hex'] for file in ('inputs.tsv','screened.tsv.gz','moment-inputs.tsv','moment-screened.tsv.gz')
          for r in read(HERE/file)}
    cert=Cert(args.pari)
    inputs,screened,frequency=[],[],[]
    def get(rng,width,seed,tag,idx):
        while True:
            p,q=sorted((draw_candidate_prime(width,rng),draw_candidate_prime(192-width,rng)))
            n=p*q
            hn=f'{n:x}'
            if p!=q and n.bit_length()==192 and hn not in used and cert.prime(p) and cert.prime(q):
                break
        used.add(hn)
        k=choose(hn.encode())
        assert k
        return dict(seed=seed,bits=192,group=tag,index=idx,signed_k=k,n_hex=hn,p_hex=f'{p:x}',q_hex=f'{q:x}')
    try:
        for seed in SEEDS:
            rng=random.Random(f'route192/balanced/{seed}')
            neg=picks=0
            for i in range(64+1500):
                r=get(rng,96,seed,'background' if i<64 else 'screened',i)
                screened.append(r)
                if i<64:
                    neg+=r['signed_k']<0
                    if i<12: inputs.append(dict(r,group='unconditional'))
                elif r['signed_k']<0:
                    inputs.append(dict(r,group='negative'))
                    picks+=1
                    if picks==6: break
            frequency.append(dict(seed=seed,bits=192,background=64,picked_negative=neg,screened=i+1-64,selected=picks))
            for tag,width,count in [('third',64,4),('warm',96,1)]:
                local=random.Random(f'route192/{tag}/{seed}')
                for i in range(count): inputs.append(get(local,width,seed,tag,i))
    finally:
        cert.close()
    for name,records in [('route_inputs.tsv',inputs),('route_screened.tsv.gz',screened),('route_frequency.tsv',frequency)]:
        save(args.out/name,list(records[0]),records)


def benchmark(args):
    base=args.providers.resolve()
    root=args.route.resolve()
    refs=args.references.resolve()
    branches={'route':root,'balanced0':base/'balanced/m0','balanced3':base/'balanced/m3',
              'general0':base/'general/m0','msiqs':refs}
    paths=[Path(__file__),HERE/'study.py',HERE/'route_protocol.md',args.out/'route_inputs.tsv',
           args.runner,args.a4,args.runner.parent/'runner-build.json',args.selector]
    paths += [d/('msiqs.dylib' if k=='msiqs' else 'retained.dylib') for k,d in branches.items()]
    for name in ('WIDE_ROUTE_M3','WIDE_ROUTE_MSIQS','WIDE_ROUTE_SELECTOR'):
        if name in os.environ: raise ValueError('Use fixed default route library mapping')
    cfg={str(p.resolve()):sha(p) for p in paths}
    out=args.out
    scratch=args.work
    scratch.mkdir(exist_ok=True,parents=True)
    cfgpath=scratch/'config.json'
    if cfgpath.exists(): assert json.loads(cfgpath.read_text())==cfg
    else: cfgpath.write_text(json.dumps(cfg,indent=2)+'\n')
    panel=read(out/'route_inputs.tsv')
    records=[]
    for rep in range(3):
        cases=[r for r in panel if r['group']!='warm']
        random.Random(f'route192/caseorder/{rep}').shuffle(cases)
        warm=next(r for r in panel if r['group']=='warm' and int(r['seed'])==SEEDS[rep%2])
        requests=[(warm,True)]+[(r,False) for r in cases]
        for w in ((1,2) if rep%2==0 else (2,1)):
            offset=(2*rep+w-1)%len(ARMS)
            for arm in ARMS[offset:]+ARMS[:offset]:
                path=scratch/f'{rep}-192-{w}-{arm}.json'
                if not path.exists():
                    mode=('msiqs' if arm=='msiqs' else 'retained')+str(w)
                    block=dict(repeat=rep,bits=192,workers=w)
                    rec=measure(args,block,arm,mode,branches[arm],requests)
                    temp=path.with_suffix('.tmp')
                    temp.write_text(json.dumps(rec))
                    temp.replace(path)
                records.append(json.loads(path.read_text()))
            print(f'route rotation {rep+1}/3 cap {w} complete',flush=True)
    for i,name in enumerate(('route_calls.tsv.gz','route_failures.tsv','route_blocks.tsv')):
        data=[r for record in records for r in record[i]]
        save(out/name,list(data[0]) if data else 'repeat bits workers arm n_hex warm status detail'.split(),data)
    (out/'route_pins.json').write_text(cfgpath.read_text())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation',choices=('generate','measure'))
    p.add_argument('--out',type=Path,default=HERE)
    p.add_argument('--work',type=Path,default=Path('/private/tmp/qs-widersign-route-measure-01'))
    p.add_argument('--selector',type=Path,default=Path('/private/tmp/qs-widersign/qa/balanced/m3/retained.dylib'))
    p.add_argument('--providers',type=Path,default=Path('/private/tmp/qs-widersign'))
    p.add_argument('--route',type=Path,default=Path('/private/tmp/qs-widersign-route'))
    p.add_argument('--runner',type=Path,default=Path('/private/tmp/qs-widersign-runner/runner'))
    p.add_argument('--references',type=Path,default=REF)
    p.add_argument('--a4',type=Path,default=A4)
    p.add_argument('--pari',type=Path,default=PARI)
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    (generate if args.operation=='generate' else benchmark)(args)


if __name__=='__main__':
    main()
