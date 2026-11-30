"""Generate and replay the preregistered mainline signed-quarter factorization panel."""
import argparse
from collections import Counter
import csv
import ctypes
import gzip
import hashlib
import io
import json
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'cofactor_strategy'))
from study_setup import Cert, PARI, draw_candidate_prime

SEEDS=(1180007,1180031)
WIDTHS=(144,168,192)
FIELDS='seed bits group index signed_k n_hex p_hex q_hex'.split()
FREQUENCY='seed bits background picked_negative screened selected'.split()


def rows(path):
    opener=gzip.open if path.suffix=='.gz' else open
    with opener(path,'rt') as f:
        yield from csv.DictReader((line for line in f if not line.startswith('#')),delimiter='\t')


def prior_inputs():
    known=set()
    files=[]
    for path in sorted(HERE.parents[1].rglob('*.tsv*')):
        if path.parent==HERE or not path.is_file() or not any(tag in path.name for tag in ('inputs','screened','corpus')):
            continue
        used=False
        for r in rows(path):
            h=(r.get('n_hex') or '').strip()
            if h:
                n=int(h,16)
                if n.bit_length() in WIDTHS:
                    known.add(n)
                    used=True
        if used: files.append(str(path.relative_to(HERE.parents[1])))
    return known, files


def choose_api(path):
    fn=ctypes.CDLL(str(path.resolve())).native_choice
    fn.argtypes=[ctypes.c_char_p,ctypes.POINTER(ctypes.c_int),ctypes.POINTER(ctypes.c_uint),ctypes.POINTER(ctypes.c_uint)]
    fn.restype=ctypes.c_int
    def choose(hn):
        k,fb,ref=ctypes.c_int(),ctypes.c_uint(),ctypes.c_uint()
        if fn(hn.encode(),ctypes.byref(k),ctypes.byref(fb),ctypes.byref(ref))!=1 or k.value==0 or fb.value==0:
            raise ValueError(('native_choice rejected',hn))
        return k.value
    return choose


def encode(fields,data,compressed):
    out=io.StringIO()
    w=csv.DictWriter(out,fields,delimiter='\t',lineterminator='\n')
    w.writeheader();w.writerows(data)
    text=out.getvalue().encode()
    return gzip.compress(text,mtime=0) if compressed else text


def generate(args):
    choose=choose_api(args.selector)
    previous,prior_files=prior_inputs()
    seen=set()
    cert=Cert(args.pari)
    inputs,screened,freq=[],[],[]
    factor_cache=set()
    def prove(n):
        if n not in factor_cache:
            if not cert.prime(n): raise ValueError(('generator returned composite',n))
            factor_cache.add(n)
    def case(seed,bits,group,index,smaller,rng):
        while True:
            p,q=sorted((draw_candidate_prime(smaller,rng),draw_candidate_prime(bits-smaller,rng)))
            n=p*q
            if n.bit_length()==bits and p!=q and n not in seen and n not in previous:
                prove(p); prove(q)
                break
        seen.add(n)
        h=f'{n:x}'
        return dict(seed=seed,bits=bits,group=group,index=index,signed_k=choose(h),
                    n_hex=h,p_hex=f'{p:x}',q_hex=f'{q:x}')
    try:
        for seed in SEEDS:
            for bits in WIDTHS:
                rng=random.Random(f'mainline-moment/balanced/{seed}/{bits}')
                neg=picks=0
                for i in range(64+1000):
                    r=case(seed,bits,'background' if i<64 else 'screened',i,bits//2,rng)
                    screened.append(r)
                    if i<64:
                        neg+=int(r['signed_k']<0)
                        if i<10: inputs.append(dict(r,group='unconditional'))
                    elif r['signed_k']<0:
                        inputs.append(dict(r,group='negative'))
                        picks+=1
                        if picks==6: break
                freq.append(dict(seed=seed,bits=bits,background=64,picked_negative=neg,screened=i+1-64,selected=picks))
                for group,smaller,count in [('third',bits//3,4),('warm',bits//2,1)]:
                    rng=random.Random(f'mainline-moment/{group}/{seed}/{bits}')
                    for i in range(count):
                        inputs.append(case(seed,bits,group,i,smaller,rng))
    finally: cert.close()
    for f,fields,data in [('inputs.tsv',FIELDS,inputs),('screened.tsv.gz',FIELDS,screened),('frequency.tsv',FREQUENCY,freq)]:
        target=args.out/f
        blob=encode(fields,data,f.endswith('.gz'))
        if args.replay:
            if target.read_bytes()!=blob: raise ValueError(('replay mismatch',target))
        else:
            if target.exists() and target.read_bytes()!=blob: raise ValueError(('different existing panel',target))
            target.write_bytes(blob)
    counts=Counter(r['group'] for r in inputs)
    print('Inputs',dict(counts),'screened',len(screened),'distinct products',len(seen),'PARI-proven distinct factors',len(factor_cache))
    print('Prior named manifests with overlapping widths:',len(prior_files),'prior distinct moduli excluded:',len(previous))
    print('SHA-256 quarter selector',hashlib.sha256(args.selector.read_bytes()).hexdigest())
    print('SHA-256 PARI',hashlib.sha256(args.pari.read_bytes()).hexdigest())
    print(json.dumps(freq))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=HERE)
    ap.add_argument('--pari',type=Path,default=PARI)
    ap.add_argument('--selector',type=Path,default=Path('/private/tmp/qs-mainline-moment/quarter/retained.dylib'))
    ap.add_argument('--replay',action='store_true',help='regenerate and compare without writing files')
    a=ap.parse_args();a.out.mkdir(exist_ok=True,parents=True);generate(a)

if __name__=='__main__':
    main()
