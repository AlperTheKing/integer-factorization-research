"""Measure complete scalar or two-worker factorizations on a fixed panel."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'order_geometry'))
from study import cpu_ticks, machine_busy

NATIVE = Path(os.environ.get('DYADIC_NATIVE','/private/tmp/qs-native-dyadic01'))
ENGINE = Path(os.environ.get('DYADIC_RUNNER','/private/tmp/order-geometry-engine/runner'))
A4 = Path(os.environ.get('A4PAIR_LIB','/private/tmp/pairproof-a4-01/liba4pair.dylib'))
REF = Path(os.environ.get('PAIRPROOF_REFERENCES','/private/tmp/parallel-ref-01'))
GRID = Path(os.environ.get('DYADIC_GRID','/private/tmp/tifa104-tune-study/trained/grid'))
EMPTY = Path(os.environ.get('DYADIC_EMPTY','/private/tmp/cofactor-study-empty-01'))
FAMILY = Path(os.environ.get('DYADIC_FAMILY','/private/tmp/libqs-dyadic-family.dylib'))
SIGNED = Path(os.environ.get('DYADIC_SIGNED','/private/tmp/qs-signed-family/libsign.dylib'))

def read(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:
        return list(csv.DictReader(f,delimiter='\t'))

def save(path, columns, rows):
    text=io.StringIO()
    w=csv.DictWriter(text,fieldnames=columns,delimiter='\t',lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    data=text.getvalue().encode()
    path.write_bytes(gzip.compress(data,mtime=0) if path.suffix=='.gz' else data)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def arms(which):
    if which in ('native1','native2'):
        workers=which[-1]
        return [(f'e{e}-{workers}', ['retained'+workers], NATIVE / f'e{e}',None)
                for e in (0,2,3,4)]
    if which=='reference':
        return [(m,[m],REF,None) for m in ('stock1','retained1','msiqs1','flint1','parifactor1','sieve')]
    if which=='family':
        return [(name,['single',stage],REF,FAMILY) for name,stage in
                [('power','cross1'),('anchor','cross4'),('prime-square','cross12')]] + [('sieve',['sieve'],REF,None)]
    return [(name,['single',stage],REF,SIGNED) for name,stage in
            [('ordinary','negoriginal'),('positive','negpositive'),('negative','negnegative'),('choice','negchoice')]] + [('sieve',['sieve'],REF,None)]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('section',choices=('native1','native2','reference','family','signed'))
    ap.add_argument('panel',choices=('train','holdout'))
    ap.add_argument('out',type=Path)
    a=ap.parse_args()
    conditions=arms(a.section)
    rows=read(HERE/'inputs.tsv')
    widths=(72,80,96) if a.section=='signed' else (72,80,96,104,120,128)
    a.out.mkdir(parents=True,exist_ok=True)
    tag=f'{a.section}-{a.panel}'
    freeze=HERE/'policy.json'
    if a.panel=='holdout' and a.section.startswith('native') and not freeze.exists():
        raise ValueError('train and freeze both width rules before confirmation')
    paths=[Path(__file__),HERE/'inputs.tsv',HERE/'protocol.md',ENGINE,A4,GRID/'siqs.tuning']
    if a.section.startswith('native'):
        paths.extend(d/'retained.dylib' for _,_,d,_ in conditions)
        if a.panel=='holdout': paths.append(freeze)
    else:
        paths.extend(p for p in [FAMILY if a.section=='family' else SIGNED if a.section=='signed' else None] if p)
        paths.extend(REF.glob('*.dylib'))
    pins={str(p):digest(p) for p in paths}
    (a.out/f'{tag}-pins.json').write_text(json.dumps(pins,indent=2)+'\n')
    calls=[]
    rounds=4 if a.panel=='train' else 6
    for repeat in range(rounds):
        for bits in widths:
            selected=[r for r in rows if r['panel']==a.panel and int(r['bits'])==bits]
            warm=[r for r in rows if r['panel']=='warm' and int(r['bits'])==bits]
            random.Random(f'family-order/{a.panel}/{bits}/{repeat}').shuffle(selected)
            panel=warm+selected
            payload=''.join(r['n_hex']+'\n' for r in panel)
            shift=(repeat+widths.index(bits))%len(conditions)
            order=conditions[shift:]+conditions[:shift]
            for name,arguments,dir_,lib in order:
                env={**os.environ,'OMP_NUM_THREADS':'1','A4PAIR_LIB':str(A4),
                     'PAIRPROOF_REFERENCES':str(dir_),'TIFA_TUNING_DIR':str(GRID if bits<=104 else EMPTY)}
                if lib is not None: env['CROSS_LIB']=str(lib)
                ticks=cpu_ticks()
                run=subprocess.run([ENGINE,*arguments],input=payload,env=env,text=True,capture_output=True,timeout=120)
                busy=machine_busy(ticks,cpu_ticks())
                if run.returncode:
                    raise RuntimeError(f'{name} {bits}, last lines={run.stdout.splitlines()[-1:]}, {run.stderr[-1000:]}')
                for i,(r,line) in enumerate(zip(panel,run.stdout.splitlines(),strict=True)):
                    mode,n,p,q,wall,cpu,winner,hit=line.split()
                    if not (mode==arguments[0] and n==r['n_hex'] and int(p,16)*int(q,16)==int(n,16)
                            and [p,q]==[r['p_hex'],r['q_hex']]):
                        raise ValueError((name,r,line))
                    if i>=len(warm):
                        calls.append(dict(repeat=repeat,bits=bits,shape=r['shape'],seed=r['seed'],arm=name,
                                          n_hex=n,p_hex=p,q_hex=q,wall_ns=wall,cpu_ns=cpu,winner=winner,hit=hit,busy_pct=busy))
    save(a.out/f'{tag}-calls.tsv.gz',list(calls[0]),calls)
    print(tag,len(calls),'certified pairs')
if __name__=='__main__':
    main()
