"""Small end-to-end A4 check of each release, without retaining timing data."""
import csv
import json
import os
from pathlib import Path
import subprocess

from native_build import HERE, sha
from reduced_build import MOUNTS

A4=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib')
RUNNER=Path('/private/tmp/qs-norm-runner/runner')
CASES=[
    ('one_half',144,1),('two_half',144,2),('one_threequarters',144,2),
    ('two_threequarters',144,1),('two_half_k2',144,1),
    ('one_half',168,2),('two_half_k2',192,2),
]


def main():
    with (HERE.parent/'sieve_norm/inputs.tsv').open() as f:
        prior=list(csv.DictReader(f,delimiter='\t'))
    pins=json.loads((HERE/'reduced-build.json').read_text())['builds']
    results=[]
    for name,bits,cap in CASES:
        row=next(r for r in prior if int(r['bits'])==bits and r['group']=='balanced')
        path=MOUNTS/name
        for file,key in [('retained.dylib','wrapper'),('reduced_core.dylib','core'),('librust_quarter.dylib','selector')]:
            assert sha(path/file)==pins[name][key]
        env=dict(os.environ,PAIRPROOF_REFERENCES=str(path), A4PAIR_LIB=str(A4))
        p=subprocess.run([RUNNER,f'retained{cap}'],env=env,input=row['n_hex']+'\n',
                         capture_output=True,text=True,check=True,timeout=30)
        mode,n,a,b,_,_,pv,qv,_,_=p.stdout.strip().split()
        assert mode==f'retained{cap}' and (n,a,b)==tuple(row[k+'_hex'] for k in 'npq')
        assert int(a,16)*int(b,16)==int(n,16) and (pv,qv)==('2','2')
        results.append(dict(arm=name,bits=bits,cap=cap,n_hex=n,p_hex=a,q_hex=b,p_a4=pv,q_a4=qv))
    (HERE/'reduced-check.json').write_text(json.dumps(dict(runner=sha(RUNNER),a4=sha(A4),records=results),indent=2)+'\n')
    print('Verified known prime pairs with A4:',len(results))

if __name__=='__main__':
    main()
