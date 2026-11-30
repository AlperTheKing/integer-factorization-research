"""Check actual native setup and independently count the splitting primes on the fresh panel."""
import csv
import ctypes as ct
import json
from math import isqrt
from pathlib import Path

from native_build import BASE, HERE, sha
from reduced_build import MODES, MOUNTS

FIELDS = 'k fb q M P L R max_lp target relation_extra bids d'.split()
REALS = 'K nominal_hit sieve_hit'.split()


def odd_primes(bound):
    flags = bytearray([1]) * (bound+1)
    for i in range(2,isqrt(bound)+1):
        if flags[i]:
            flags[i*i::i] = bytes((bound-i*i)//i+1)
    return [v for v in range(3,bound+1,2) if flags[v]]


def main():
    core=MOUNTS/'reduced_core.dylib'
    assert sha(core)==json.loads((HERE/'reduced-build.json').read_text())['core']
    select=ct.CDLL(str(core)).reduced_setup
    select.argtypes=[ct.c_char_p,ct.c_uint,ct.POINTER(ct.c_int64),ct.POINTER(ct.c_double)]
    select.restype=ct.c_int
    root_choice=ct.CDLL(str(BASE/'quarter/retained.dylib')).native_choice
    root_choice.argtypes=[ct.c_char_p,ct.POINTER(ct.c_int),ct.POINTER(ct.c_uint),ct.POINTER(ct.c_uint)]
    root_choice.restype=ct.c_int
    with (HERE/'reduced_inputs.tsv').open() as f:
        panel=list(csv.DictReader(f,delimiter='\t'))
    assert len(panel)==len({r['n_hex'] for r in panel})==42
    result=[]
    for r in panel:
        hx=r['n_hex'].encode()
        k,fb,refine=ct.c_int(),ct.c_uint(),ct.c_uint()
        assert root_choice(hx,ct.byref(k),ct.byref(fb),ct.byref(refine))==1
        n=int(r['n_hex'],16)
        sample=[]
        for number,mode in enumerate(MODES):
            g=(ct.c_int64*len(FIELDS))()
            d=(ct.c_double*len(REALS))()
            assert select(hx,number,g,d)==1,(r,mode)
            a=dict(zip(FIELDS,g))|dict(zip(REALS,d))
            assert a['k']==k.value
            assert a['d']==(2 if (n*a['k'])%8==1 else 1)
            if not sample:
                assert a['fb']==fb.value
                good=[2]+[p for p in odd_primes(a['P']) if pow((n*a['k'])%p,(p-1)//2,p)!=p-1]
                assert len(good)==a['fb']
            full=sample[0] if sample else a
            count=fb.value if number<2 else fb.value*3//4 if 'threequarters' in mode else fb.value//2
            assert a['fb']==count and a['P']==good[count-1] and a['M']==full['M'] and a['q']==full['q']
            assert a['K']==full['K']*(2 if mode=='two_half_k2' else 1)
            assert a['L']==int(a['K']*a['P'])
            assert a['max_lp']==(1 if mode.startswith('one') else 2)
            assert a['R']==a['L']*(a['P'] if a['max_lp']==2 else 1)
            assert a['sieve_hit']==max(a['nominal_hit'],2*a['R'])
            assert a['target']==a['fb']+1+a['relation_extra'] and a['bids']==1
            sample.append(a)
            result.append(dict(bits=r['bits'],seed=r['seed'],group=r['group'],index=r['index'],
                               n_hex=r['n_hex'],arm=mode,full_fb=fb.value,**a))
    with (HERE/'reduced-parameters.tsv').open('w') as f:
        writer=csv.DictWriter(f,list(result[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(result)
    print('Independent signed k and factor-base count checks:',len(result),flush=True)

if __name__=='__main__':
    main()
