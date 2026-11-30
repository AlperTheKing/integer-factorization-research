"""Run and audit the predeclared resident two-factor A4 cost measurement."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
from statistics import mean, median
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'wider_sign'))
from panel import Cert, PARI

A4_SHA='53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae'

def read(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:
        return list(csv.DictReader(f,delimiter='\t'))

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def analyze(root):
    panel=read(root/'inputs.tsv')
    labels=[r for r in panel if r['group']!='warm']
    lookup={r['n_hex']:r for r in labels}
    raw=read(root/'a4_cost_calls.tsv.gz')
    times=defaultdict(dict)
    status=Counter()
    for r in raw:
        n=r['n_hex']; rep,pos=map(int,(r['repeat'],r['position']))
        index=(13*rep+(37 if rep%2==0 else 120-37)*pos)%120
        assert 0<=rep<9 and 0<=pos<120 and n==labels[index]['n_hex'] and rep not in times[n]
        assert all(r[k] in ('1','2') for k in ('p_status','q_status'))
        assert int(r['wall_ns'])>0
        times[n][rep]=int(r['wall_ns'])
        status[r['p_status']+','+r['q_status']]+=1
    assert len(raw)==1080 and set(times)==set(lookup) and all(len(x)==9 for x in times.values())
    full=defaultdict(lambda:defaultdict(dict))
    for r in read(root/'calls.tsv.gz'):
        arm,worker,n,rep=r['arm'],r['workers'],r['n_hex'],int(r['repeat'])
        if arm=='main_quarter' and worker in ('1','2'):
            assert n in lookup and rep not in full[worker][n]
            full[worker][n][rep]=int(r['wall_ns'])
    assert all(set(v).issubset({0,1,2}) for by_worker in full.values() for v in by_worker.values())
    summary=[]
    for bits in ('all','144','168','192'):
        for group in ('all','unconditional','negative','third'):
            ns=[n for n,r in lookup.items() if bits in ('all',r['bits']) and group in ('all',r['group'])]
            if not ns: continue
            a4=mean(median(times[n].values()) for n in ns)
            row=dict(bits=bits,group=group,cases=len(ns),a4_pair_us=f'{a4/1000:.3f}')
            for w in ('1','2'):
                complete=[n for n in ns if set(full[w][n])=={0,1,2}]
                row['quarter_'+w+'w_complete']=len(complete)
                wall=mean(median(full[w][n].values()) for n in complete) if len(complete)==len(ns) else None
                row['quarter_'+w+'w_us']=f'{wall/1000:.3f}' if wall else ''
                row['a4_pct_'+w+'w']=f'{100*a4/wall:.4f}' if wall else ''
            summary.append(row)
    with (root/'a4_cost_summary.tsv').open('w') as out:
        table=csv.DictWriter(out,list(summary[0]),delimiter='\t',lineterminator='\n')
        table.writeheader();table.writerows(summary)
    return dict(calls=len(raw),statuses=dict(status),scope=summary[0])

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=HERE)
    ap.add_argument('--pari',type=Path,default=PARI)
    ap.add_argument('--gmp',type=Path,default=Path('/opt/homebrew/opt/gmp'))
    ap.add_argument('--a4',type=Path,default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    ap.add_argument('--binary',type=Path,help='use a precompiled copy of the Rust worker')
    ap.add_argument('--analyze-only',action='store_true')
    a=ap.parse_args()
    if a.analyze_only:
        print(analyze(a.root))
        return
    if sha(a.a4)!=A4_SHA: raise ValueError('unexpected A4 binary')
    panel=read(a.root/'inputs.tsv')
    if len(panel)!=126: raise ValueError('panel size')
    factors=set()
    for r in panel:
        n,p,q=(int(r[c],16) for c in ('n_hex','p_hex','q_hex'))
        if not (p*q==n and 1<p<q and n.bit_length()==int(r['bits'])): raise ValueError(r)
        factors.update([p,q])
    cert=Cert(a.pari)
    try:
        for p in sorted(factors):
            if not cert.prime(p): raise ValueError('composite factor label')
    finally: cert.close()
    with tempfile.TemporaryDirectory() as tmp:
        binary=a.binary or Path(tmp)/'a4-cost'
        compile_cmd=['rustc','--edition','2021','-C','opt-level=3','-C','target-cpu=generic',
                     '-L',str(a.gmp/'lib'),str(HERE/'a4_cost.rs'),'-o',str(binary)]
        if not a.binary:
            subprocess.run(compile_cmd,check=True)
        run=subprocess.run([binary,a.a4,a.root/'inputs.tsv'],capture_output=True,check=True,timeout=90)
        (a.root/'a4_cost_calls.tsv.gz').write_bytes(gzip.compress(run.stdout,mtime=0))
        output=analyze(a.root)
        output.update(a4=A4_SHA,panel=sha(a.root/'inputs.tsv'),independent_pari_prime_labels=len(factors),
                      clocks='Rust Instant monotonic wall time',binary=sha(binary),rust=sha(HERE/'a4_cost.rs'),
                      factorization_times=sha(a.root/'calls.tsv.gz'),rustc=subprocess.check_output(['rustc','--version'],text=True).strip())
    (a.root/'a4_cost_check.json').write_text(json.dumps(output,indent=2)+'\n')
    print(output['scope'])

if __name__=='__main__': main()
