"""Check the exact target and byte-score certificate at the actual interval."""
import argparse
import csv
import ctypes as c
import json
from math import isqrt
import os
from pathlib import Path
import subprocess

from interval_build import HERE, MODES, MOUNTS
from native_build import sha
from reduced_build import MOUNTS as EARLIER
from reduced_parameters import FIELDS, REALS, odd_primes

RUNNER=Path('/private/tmp/qs-norm-runner/runner')
A4=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib')
FULL_KEYS=FIELDS+['window_factor','envelope_bits']


def selectors():
    old=c.CDLL(str(EARLIER/'reduced_core.dylib')).reduced_setup
    args=[c.c_char_p,c.c_uint,c.POINTER(c.c_int64),c.POINTER(c.c_double)]
    old.argtypes=args
    old.restype=c.c_int
    path=MOUNTS/'interval_core.dylib'
    assert sha(path)==json.loads((HERE/'interval-native-build.json').read_text())['core']
    new=c.CDLL(str(path)).interval_setup
    new.argtypes=args+[c.c_char_p,c.c_char_p]
    new.restype=c.c_int
    return old,new


def verify(row,old,new):
    hex_n=row['n_hex'].encode()
    n=int(hex_n,16)
    previous=(c.c_int64*len(FIELDS))()
    raw=(c.c_double*len(REALS))()
    assert old(hex_n,0,previous,raw)
    full=dict(zip(FIELDS,previous))|dict(zip(REALS,raw))
    k=full['k']
    splits=[2]+[p for p in odd_primes(full['P']) if pow(n*k%p,(p-1)//2,p)!=p-1]
    assert len(splits)==full['fb']
    out=[]
    for i,mode in enumerate(MODES):
        vals=(c.c_int64*len(FULL_KEYS))()
        a,b = c.create_string_buffer(128),c.create_string_buffer(128)
        assert new(hex_n,i,vals,raw,a,b)
        r=dict(zip(FULL_KEYS,vals))|dict(zip(REALS,raw))
        denominator={'third':3,'quarter':4,'half':2,'one':3}[mode.split('_')[0]]
        expected_M=full['M'] if mode.endswith('_full') else max(4096,256*(full['M']//(256*denominator)))
        assert (r['k'],r['q'],r['d'],r['K'])==(full['k'],full['q'],full['d'],full['K'])
        assert r['M']==expected_M and r['fb']==full['fb']//denominator and r['P']==splits[r['fb']-1]
        assert r['max_lp']==(1 if mode=='one_third_scaled' else 2)
        assert r['L']==int(r['K']*r['P']) and r['R']==r['L']*(r['P'] if r['max_lp']==2 else 1)
        assert r['target']==r['fb']+1+r['relation_extra'] and r['bids']==1
        assert r['sieve_hit']==max(r['nominal_hit'],2*r['R'])
        d=r['d']
        scale=26807812258 if k<0 else 15553661061
        target=isqrt(abs(k)*n*scale**2)//(10**10*d*expected_M)
        assert target==int(a.value,16) and r['window_factor']==2
        lower=(target+1)//2
        upper=target*2
        h=r['q']+2*(d-1)
        qm=(upper*(2*d*expected_M+h)**2+4*d-1)//(4*d)
        qm+=(abs(k)*n+d*lower-1)//(d*lower)
        if d==2:
            qm//=4
        assert qm==int(b.value,16) and qm.bit_length()==r['envelope_bits']
        out.append(dict(n_hex=row['n_hex'],bits=row['bits'],seed=row['seed'],group=row['group'],
                        index=row['index'],arm=mode,full_fb=full['fb'],full_M=full['M'],
                        target_A_hex=a.value.decode(),norm_upper_hex=b.value.decode(),**r))
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('smoke','panel'))
    args=parser.parse_args()
    old,new=selectors()
    if args.stage=='panel':
        with (HERE/'interval_inputs.tsv').open() as f:
            panel=list(csv.DictReader(f,delimiter='\t'))
        assert len(panel)==len({r['n_hex'] for r in panel})==30
        data=[r for row in panel for r in verify(row,old,new)]
        with (HERE/'interval-native-parameters.tsv').open('w') as f:
            writer=csv.DictWriter(f,list(data[0]),delimiter='\t',lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        print('Recorded',len(data),'exact target and certificate checks;',sum(r['k']<0 for r in data),'negative')
        return
    with (HERE.parent/'sieve_norm/inputs.tsv').open() as f:
        training=list(csv.DictReader(f,delimiter='\t'))
    with (HERE.parent/'mainline_moment/inputs.tsv').open() as f:
        training.extend(csv.DictReader(f,delimiter='\t'))
    by_width={}
    for bits in ('144','168','192'):
        for row in (r for r in training if r['bits']==bits and r['group']!='warm'):
            checked=verify(row,old,new)
            key=(bits,checked[0]['k']<0)
            by_width.setdefault(key,(row,checked))
            if (bits,True) in by_width and (bits,False) in by_width:
                break
    cases=[('third_full','144',False,1),('quarter_full','144',True,2),
           ('third_scaled','144',True,1),('quarter_scaled','144',False,2),
           ('half_scaled','168',False,1),('one_third_scaled','168',True,2),
           ('quarter_scaled','192',True,2)]
    result=[]
    for mode,bits,negative,cap in cases:
        r,checked=by_width[bits,negative]
        dir=MOUNTS/mode
        info=json.loads((HERE/'interval-native-build.json').read_text())['builds'][mode]
        assert sha(dir/'retained.dylib')==info['dso'] and sha(dir/'interval_core.dylib')==info['core']
        assert sha(dir/'librust_quarter.dylib')==info['selector']
        run=subprocess.run([RUNNER,f'retained{cap}'],input=r['n_hex']+'\n',capture_output=True,text=True,
                           check=True,timeout=30,env=dict(os.environ,PAIRPROOF_REFERENCES=str(dir),A4PAIR_LIB=str(A4)))
        actual,n,p,q,_,_,pv,qv,_,_=run.stdout.strip().split()
        assert actual==f'retained{cap}' and (n,p,q)==tuple(r[k+'_hex'] for k in 'npq')
        assert int(p,16)*int(q,16)==int(n,16) and pv==qv=='2'
        entry=next(s for s in checked if s['arm']==mode)
        result.append(dict(**entry,p_hex=p,q_hex=q,p_a4=pv,q_a4=qv,cap=cap))
    (HERE/'interval-native-check.json').write_text(json.dumps(dict(records=result,runner=sha(RUNNER),a4=sha(A4)),
                                                                    indent=2)+'\n')
    print('Verified end-to-end:',len(result),'factor pairs, both signs.')

if __name__=='__main__':
    main()
