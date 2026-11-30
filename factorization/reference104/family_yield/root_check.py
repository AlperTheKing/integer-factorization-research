"""Verify every table word at every family, both returned factors, and the native retry path."""
import argparse
from collections import OrderedDict
import csv
import gzip
import json
import os
from pathlib import Path
import re
import subprocess

from family_build import HERE,sha
from native_check import A4,FIX,RUNNER,release
from root_build import ROOT,ARMS


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter='\t'))


def probe(path,q,cap,r,base_row,fixed,fault,capacity):
    env=dict(os.environ)
    env.pop('FY_FORCE_FIRST_FALLBACK',None)
    if fault: env['FY_FORCE_FIRST_FALLBACK']='1'
    p=subprocess.run([path/'root_probe',str(cap),A4],env=env,input=r['n_hex']+'\n',text=True,
                     capture_output=True,check=True,timeout=120)
    end,=[line.split()[1:] for line in p.stdout.splitlines() if line.startswith('END ')]
    assert tuple(end)==(r['p_hex'],r['q_hex'],'2','2')
    m=re.search(r'siqs used (\d+) families, (\d+) polynomials, (\d+) candidates, (\d+) LP-free relations',p.stdout)
    geom=re.search(r'siqs 1-LP, policy \[198-218\], q (\d+), FB (\d+), M (\d+)',p.stdout)
    fb=int(geom[2])
    degree=int(re.search(r'siqs mult (-?\d+), d (\d+)',p.stdout)[2])
    assert int(geom[1])==q and (not base_row or (fb,degree)==(int(base_row['fb']),int(base_row['d'])))
    families,polys,candidates,full=map(int,m.groups())
    smooth,one_lp=map(int,re.search(r'siqs accepted (\d+) smooth, (\d+) one-LP',p.stdout).groups())
    worker_hist={}
    caches={}
    absent=0
    forced=0
    deltas=set()
    counts=dict()
    evidence=[]
    for line in p.stderr.splitlines():
        if not line.startswith('ROOT_FAMILY '): continue
        a,worker,bits,n,arity,d,delta,status,words,hits,misses,*indices=line.split()[1:]
        bits,n,arity,d,delta,words,hits,misses=map(int,(bits,n,arity,d,delta,words,hits,misses))
        assert (bits,n,arity,d)==(int(r['bits']),fb,q,degree)
        ix=tuple(map(int,indices))
        assert len(ix)==q and tuple(sorted(set(ix)))==ix and 0<ix[0] and ix[-1]<fb
        assert status in ('verified','forced','fallback')
        assert delta in (0,1) and (d==2 or delta==0)
        deltas.add(delta)
        h,m,ordinal=worker_hist.get(worker,(0,0,len(worker_hist)))
        dh,dm=hits-h,misses-m
        assert dh>=0 and dm>=0 and dh+dm==q
        lru=caches.setdefault(worker,OrderedDict())
        misses_predicted=0
        for idx in ix:
            if idx not in lru:
                misses_predicted+=1
                if len(lru)==capacity: lru.popitem(last=False)
            lru[idx]=None
            lru.move_to_end(idx)
        assert dm==misses_predicted
        worker_hist[worker]=(hits,misses,ordinal)
        if status=='forced': forced+=1
        elif status=='fallback': absent+=1
        assert words==(n*(q+1) if status=='verified' else 0)
        counts[status]=counts.get(status,0)+1
        evidence.append((a,ordinal,delta,status,words,dh,dm,','.join(indices)))
    assert len(evidence)==families and absent==0 and forced==(len(worker_hist) if fault else 0)
    assert len(worker_hist)==cap and len({r[0] for r in evidence})==families
    if cap==1 and base_row:
        observed=(families,polys,candidates,full,smooth,one_lp)
        expected=tuple(int(base_row[k]) for k in ('families_sieved','executed_polys','candidates','full_rows','distinct_smooth','distinct_one_lp'))
        assert observed==expected
        assert [a[0] for a in evidence]==[a['A_hex'] for a in fixed]
    return dict(q=q,cap=cap,bits=int(r['bits']),d=degree,n_hex=r['n_hex'],fault=fault,
                q_factor_p_hex=r['p_hex'],q_factor_q_hex=r['q_hex'],p_a4=end[2],q_a4=end[3],
                families=families,polys=polys,candidates=candidates,full_rows=full,smooth=smooth,one_lp=one_lp,
                generators=len(worker_hist),compared_families=counts.get('verified',0),forced_fallbacks=forced,
                unexpected_fallbacks=absent,compared_words=sum(e[4] for e in evidence),
                cache_hits=sum(e[5] for e in evidence),cache_misses=sum(e[6] for e in evidence),
                parity_offsets=','.join(map(str,sorted(deltas)))),evidence


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--columns',type=int,choices=(16,64),default=64)
    args=p.parse_args()
    rows=[r for r in read(FIX) if int(r['bits']) in (198,202,206)]
    baseline={(int(r['q']),int(r['cap']),r['n_hex']):r for r in read(HERE/'native-check.tsv')}
    with gzip.open(HERE/'native-families.json.gz','rt') as f:
        fixed={(r['q'],r['cap'],r['n_hex']):r['families'] for r in json.load(f)}
    dest=ROOT if args.columns==64 else ROOT/f'c{args.columns}'
    ledger=[]
    tape=[]
    builds={}
    for q in ARMS:
        path=dest/f'q{q}'
        builds[str(q)]=json.loads((path/'root-build.json').read_text())
        assert sha(path/'retained.dylib')==builds[str(q)]['release_sha256']
        for cap in (1,2):
            release(path,cap,rows)
            for r in rows:
                key=(q,cap,r['n_hex'])
                out,evidence=probe(path,q,cap,r,baseline[key],fixed[key],False,args.columns)
                ledger.append(out)
                tape.extend((q,cap,r['n_hex'],0,*e) for e in evidence)
            if q in (6,9):
                r=rows[0]
                key=(q,cap,r['n_hex'])
                out,evidence=probe(path,q,cap,r,baseline[key],fixed[key],True,args.columns)
                ledger.append(out)
                tape.extend((q,cap,r['n_hex'],1,*e) for e in evidence)
        print('checked',q,flush=True)
    # Select the first natural d=1 case from a disjoint already-labelled corpus,
    # using only N and the frozen multiplier score; do not use factor timing.
    historical=read(HERE.parent/'early_square/inputs.tsv')+read(HERE.parent/'early_square/confirm_inputs.tsv')
    historical=[r for r in historical if int(r['bits']) in (198,202,206)]
    degree_run=subprocess.run([dest/'q7/root_probe','--degree'],text=True,capture_output=True,check=True,
             input=''.join(r['n_hex']+'\n' for r in historical))
    degrees=[int(s.split()[1]) for s in degree_run.stdout.splitlines()]
    assert len(degrees)==len(historical) and set(degrees)<={1,2}
    if 1 in degrees:
        r=historical[degrees.index(1)]
        for cap in (1,2):
            release(dest/'q7',cap,[r])
            out,evidence=probe(dest/'q7',7,cap,r,None,None,False,args.columns)
            assert out['d']==1 and out['parity_offsets']=='0'
            ledger.append(out)
            tape.extend((7,cap,r['n_hex'],0,*e) for e in evidence)
    print(f'{degrees.count(1)}/{len(degrees)} supplemental natural d=1',flush=True)
    suffix='' if args.columns==64 else f'-c{args.columns}'
    with (HERE/f'root_check{suffix}.tsv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(ledger[0]),delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(ledger)
    names='q cap n_hex forced_run A_hex generator delta status compared_words cache_hits cache_misses selected_indices'.split()
    body='\t'.join(names)+'\n'+''.join('\t'.join(map(str,e))+'\n' for e in tape)
    (HERE/f'root_check_families{suffix}.tsv.gz').write_bytes(gzip.compress(body.encode(),mtime=0))
    (HERE/f'root_check_build{suffix}.json').write_text(json.dumps(
        dict(runner=sha(RUNNER),A4=sha(A4),fixtures=sha(FIX),degree_lookup=list(zip([r['n_hex'] for r in historical],degrees)),builds=builds),indent=2)+'\n')


if __name__=='__main__': main()
