"""Read low-width native msiqs timing counters for an explanatory balanced sample."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
HERE=Path(__file__).resolve().parent

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def save(path,rows):
    with path.open('w') as f:
        t=csv.DictWriter(f,list(rows[0]),delimiter='\t',lineterminator='\n')
        t.writeheader();t.writerows(rows)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--native',type=Path,default=Path('/private/tmp/qs-mainline-moment'))
    ap.add_argument('--out',type=Path,default=Path('/private/tmp/qs-sieve-norm-profile'))
    ap.add_argument('--a4',type=Path,default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    a=ap.parse_args()
    archive=json.loads((a.native/'native-build.json').read_text())
    panel=HERE.parent/'wide_prefix/level_confirmation_inputs.tsv'
    rows=[r for r in csv.DictReader(panel.open(),delimiter='\t') if r['group']=='balanced' and int(r['index'])<2]
    assert len(rows)==12 and len({r['n_hex'] for r in rows})==12
    a.out.mkdir(parents=True,exist_ok=True)
    builds={};calls=[];logs=[]
    for mode in ('stock','quarter'):
        binary=a.out/mode
        cmd=archive['builds'][mode]['command'].copy()
        assert sha(a.native/mode/'src/siqs.c')==archive['builds'][mode]['siqs.c']
        cmd=[v for v in cmd if v!='-dynamiclib' and not v.startswith('-Wl,-exported_symbol,')]
        cmd[1:1]=['-DSIQS_TIMING','-DSIQS_TIMING_MIN_BITS=128','-D_POSIX_C_SOURCE=200809L']
        i=next(i for i,v in enumerate(cmd) if v.endswith('/parallel_ref.c'))
        cmd[i]=str(HERE/'profile_driver.c');cmd[-1]=str(binary)
        subprocess.run(cmd,check=True)
        builds[mode]=dict(command=cmd,sha256=sha(binary))
        for cap in (1,2):
            run=subprocess.run([binary,str(cap),a.a4],text=True,input=''.join(r['n_hex']+'\n' for r in rows),capture_output=True,check=True,timeout=60)
            logs.append(f'{mode} workers {cap}\n'+run.stdout)
            parts=run.stdout.split('BEGIN ')[1:]
            assert len(parts)==len(rows)
            for r,block in zip(rows,parts):
                n,rest=block.split('\n',1);assert n==r['n_hex']
                def match(pattern):
                    found=re.search(pattern,rest)
                    if not found: raise ValueError((pattern,rest))
                    return found.groups()
                p,q,ap,aq=match(r'END (\w+) (\w+) (\d+) (\d+)')
                assert p==r['p_hex'] and q==r['q_hex'] and ap in ('1','2') and aq in ('1','2')
                k,d=match(r'siqs mult (-?\d+), d (\d+)')
                lps,qcount,fbs,halfm=match(r'siqs (\d+)-LP, policy \[[^\]]+\], q (\d+), FB (\d+), M (\d+)')
                phases=match(r'worker phase sums: sieve ([\d.]+), search ([\d.]+), filter ([\d.]+), resieve ([\d.]+), evaluate ([\d.]+), clear ([\d.]+)')
                candidates=match(r'profile candidates: initial (\d+), filtered (\d+), evaluated (\d+), hits (\d+)')
                families,poly,used,rels=match(r'used (\d+) families, (\d+) polynomials, (\d+) candidates, (\d+) LP-free relations')
                wall,=match(r'timing  total ([\d.]+) s')
                matrix,solver,deps=match(r'timing  matrix ([\d.]+) s, solver ([\d.]+) s, dependencies ([\d.]+)')
                row=dict(mode=mode,workers=cap,bits=int(r['bits']),seed=r['seed'],n=n,k=int(k),d=int(d),lp=int(lps),qcount=int(qcount),fb=int(fbs),M=int(halfm),
                         families=int(families),polys=int(poly),used=int(used),lp_free=int(rels),total_us=round(1e6*float(wall)),p_a4=ap,q_a4=aq)
                for key,value in zip(('initial','filtered','evaluated','resieve_hits'),candidates): row[key]=int(value)
                for key,value in zip(('sieve','search','filter','resieve','evaluate','clear','matrix','solver','dependencies'),(*phases,matrix,solver,deps)):row[key+'_us']=round(1e6*float(value))
                calls.append(row)
    (HERE/'profile_raw.txt.gz').write_bytes(gzip.compress(''.join(logs).encode(),mtime=0))
    save(HERE/'profile_calls.tsv',calls)
    summary=[]
    for mode in ('stock','quarter'):
        for cap in (1,2):
            for bits in (144,168,192):
                subset=[r for r in calls if (r['mode'],r['workers'],r['bits'])==(mode,cap,bits)]
                tot=lambda key:sum(r[key] for r in subset)
                s=dict(mode=mode,workers=cap,bits=bits,cases=len(subset),total_ms=round(tot('total_us')/len(subset)/1000,3))
                for key in ('initial','filtered','evaluated','polys','lp_free','resieve_hits'):s[key]=tot(key)
                s['postfilter_survival_pct']=round(100*tot('filtered')/tot('initial'),2)
                for key in ('sieve','search','filter','resieve','evaluate','clear','matrix','solver','dependencies'):
                    s[key+'_pct_of_wall']=round(100*tot(key+'_us')/tot('total_us'),2)
                summary.append(s)
    save(HERE/'profile_summary.tsv',summary)
    (HERE/'profile_build.json').write_text(json.dumps(dict(builds=builds,panel=sha(panel),A4=sha(a.a4)),indent=2)+'\n')
    print('verified',len(calls),'instrumented profiles')
if __name__=='__main__':main()
