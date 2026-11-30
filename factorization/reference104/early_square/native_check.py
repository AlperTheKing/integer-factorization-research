"""Confirm actual batch stop/solver and row-preserving retry on distinct small QA fixtures."""
import csv
import json
import os
from pathlib import Path
import re
import subprocess
from early_build import HERE,MODES,OUT,sha

A4=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib')
RUNNER=Path('/private/tmp/qs-early-square-runner/runner')


def trace(program,mode,cap,r,force):
    env=dict(os.environ)
    if force:
        env['EARLY_SQUARE_QA_MISS']='1'
    else:
        env.pop('EARLY_SQUARE_QA_MISS',None)
    x=subprocess.run([program,str(cap),A4],input=r['n_hex']+'\n',env=env,capture_output=True,
                     text=True,check=True,timeout=90)
    out=x.stdout
    p,q,pv,qv=re.search(r'^END (\w+) (\w+) (\d+) (\d+)$',out,re.M).groups()
    assert (p,q,pv,qv)==(r['p_hex'],r['q_hex'],'2','2')
    lp,lo,hi,qcount,fb,half=map(int,re.search(r'siqs (\d)-LP, policy \[(\d+)-(\d+)\], q (\d+), FB (\d+), M (\d+)',out).groups())
    k=int(re.search(r'siqs mult (-?\d+), d ',out)[1])
    assert lp==1 and (lo,hi)==(198,218) and fb>4095 and k>0
    calls=[(int(i),int(n)) for i,n in re.findall(r'SQ_SOLVE (\d+) (\d+)',x.stderr)]
    checks=[list(map(int,t)) for t in re.findall(r'SQ_READY (\d+) (\d+) (\d+) (\d+)',x.stderr)]
    prefix=[list(map(int,t)) for t in re.findall(r'SQ_PREFIX (\d+) (\d+)',x.stderr)]
    outcome=re.search(r'siqs used (\d+) families, (\d+) polynomials, (\d+) candidates, (\d+) LP-free relations',out)
    row=dict(mode=mode,cap=cap,bits=r['bits'],n_hex=r['n_hex'],p_hex=p,q_hex=q,p_a4=pv,q_a4=qv,
             force_first_miss=force,fb=fb,q=qcount,M=half,k=k,
             families=int(outcome[1]),polys=int(outcome[2]),candidates=int(outcome[3]),full=int(outcome[4]),
             ready=checks,solve_calls=calls,retry_prefix=prefix)
    if mode=='bids':
        assert not calls and not checks
        line=re.search(r'BIDS: (\d+) relations processed, rank (\d+)/(\d+), (\d+) dependenc(?:y|ies) \((\d+) trivial, (\d+) nontrivial, (\d+) uncertified\)',out)
        assert line and int(line[6])>0 and int(line[7])==0,out[-2500:]
        row['bids_stats']=list(map(int,line.groups()))
    else:
        assert calls and max(n for _,n in calls)<=row['full'] and checks
        assert all(c-r>=threshold for _,r,c,threshold in checks),checks
        if mode=='stock':
            assert all(s[3]==32 for s in checks)
        else:
            assert checks[0][3]==4
        if force:
            assert len(calls)>=2 and len(prefix)==1
            assert prefix[0][0]==calls[0][1] and prefix[0][1]==calls[1][1]>calls[0][1]
            assert all(s[3]==32 for s in checks[1:])
        assert re.search(r'siqs (\d+)/(\d+) dependencies tested, split found',out)
        row['tested_vs_returned']=[list(map(int,t)) for t in re.findall(r'siqs (\d+)/(\d+) dependencies tested',out)]
        row['backend_methods']=re.findall(r'siqs solve: matrix [\d.]+s, ([^,]+?) [\d.]+s, dependencies',out)
        row['reduced_matrices']=[list(map(int,t)) for t in re.findall(r'siqs matrix: (\d+) rows x (\d+) columns, (\d+) nonzeros',out)]
    return row


def release(mode,cap,r):
    env=dict(os.environ,PAIRPROOF_REFERENCES=str(OUT/mode),A4PAIR_LIB=str(A4))
    result=subprocess.run([RUNNER,f'retained{cap}'],input=r['n_hex']+'\n',env=env,text=True,
                          capture_output=True,check=True,timeout=90)
    mode_check,n,p,q,_,_,pv,qv,_,_=result.stdout.strip().split()
    assert mode_check==f'retained{cap}' and (n,p,q)==tuple(r[k+'_hex'] for k in 'npq')
    assert pv==qv=='2'
    return dict(mode=mode,cap=cap,bits=r['bits'],n_hex=n,p_hex=p,q_hex=q,p_a4=pv,q_a4=qv)


def main():
    with (HERE/'native-fixtures.tsv').open() as f:
        cases={int(r['bits']):r for r in csv.DictReader(f,delimiter='\t')}
    if (HERE/'inputs.tsv').exists():
        with (HERE/'inputs.tsv').open() as f:
            assert {r['n_hex'] for r in csv.DictReader(f,delimiter='\t')}.isdisjoint(r['n_hex'] for r in cases.values())
    pins=json.loads((HERE/'native-build.json').read_text())['builds']
    qa=json.loads((HERE/'native-trace-build.json').read_text())['builds']
    traces=[]
    releases=[]
    for mode in MODES:
        binary=OUT/'qa'/mode
        assert sha(binary)==qa[mode]['binary'] and sha(OUT/mode/'retained.dylib')==pins[mode]['solver']
        for bits,cap in ((198,1),(202,2),(206,1)):
            trace_row=trace(binary,mode,cap,cases[bits],False)
            traces.append(trace_row)
            print(mode,bits,cap,trace_row['ready'],flush=True)
        releases.append(release(mode,1,cases[198]))
        releases.append(release(mode,2,cases[202]))
    for bits,cap in ((198,1),(202,2)):
        traces.append(trace(OUT/'qa/early4','early4',cap,cases[bits],True))
        print('Injected miss',cap,traces[-1]['retry_prefix'],flush=True)
    (HERE/'native-check.json').write_text(json.dumps(dict(traces=traces,releases=releases,
            runner=sha(RUNNER),A4=sha(A4)),indent=2)+'\n')


if __name__=='__main__':
    main()
