"""Generate fresh balanced products, including a group selected only from the public modulus."""
import argparse
from collections import Counter
import ctypes
import os
from pathlib import Path
import random
from panel import Cert, PARI, draw_candidate_prime
from measure import GRID,EMPTY,HERE,read,save

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('selector',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--seed',type=int,default=1172117)
    ap.add_argument('--exclude',type=Path)
    a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    choose=ctypes.CDLL(str(a.selector.resolve())).signed_native_choice
    choose.argtypes=[ctypes.c_char_p]
    choose.restype=ctypes.c_int
    cert=Cert(PARI)
    data=[]
    observed=[]
    used={r['n_hex'] for r in read(HERE/'inputs.tsv')}
    if a.exclude: used.update(r['n_hex'] for r in read(a.exclude))
    try:
        for bits in (80,96,120,128):
            os.environ['TIFA_TUNING_DIR']=str(GRID if bits<=104 else EMPTY)
            rng=random.Random(f'signed-native-confirm/{a.seed}/{bits}')
            width=bits//2
            conditional=0
            neg=0
            for i in range(96+2000):
                while True:
                    p,q=sorted((draw_candidate_prime(width,rng),draw_candidate_prime(width,rng)))
                    n=p*q; hn=f'{n:x}'
                    if n.bit_length()==bits and p!=q and hn not in used and cert.prime(p) and cert.prime(q):
                        break
                used.add(hn)
                k=choose(hn.encode())
                assert k!=0
                if i<96:
                    neg+=int(k<0)
                if i<24 or (i>=96 and k<0):
                    group='unconditional' if i<24 else 'negative'
                    conditional+=int(i>=96)
                    data.append(dict(panel='holdout',seed=a.seed,bits=bits,shape='balanced',id=i,
                                     n_hex=hn,p_hex=f'{p:x}',q_hex=f'{q:x}',signed_k=k,group=group))
                if conditional==12: break
            observed.append(dict(bits=bits,background=96,picked_negative=neg,additional_examined=i+1-96,
                                 conditional_cases=conditional))
    finally:
        cert.close()
    save(a.out/'signed_inputs.tsv',list(data[0]),data)
    save(a.out/'signed_prevalence.tsv',list(observed[0]),observed)
    print(observed)

if __name__=='__main__':
    main()
