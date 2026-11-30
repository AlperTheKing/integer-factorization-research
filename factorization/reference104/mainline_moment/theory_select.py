"""Independent scalar reference for the signed mainline multiplier chooser."""
import argparse
import ctypes
import csv
import math
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODES = ('stock', 'positive', 'log', 'quarter')


def prime_table(bound):
    ok = bytearray([1])*(bound+1)
    ok[:2] = bytes(2)
    for j in range(2, math.isqrt(bound)+1):
        if ok[j]:
            ok[j*j::j] = bytes((bound-j*j)//j+1)
    return tuple(p for p in range(3,bound+1) if ok[p])


PRIMES = prime_table(131072)


@cache
def symbol(value, p):
    return pow(value % p,(p-1)//2,p)


@cache
def weights(p):
    z = p**0.25
    return (math.log(p)/p, 2*math.log(p)/(p-1),
            4*math.log1p((z-1)/p), 4*math.log1p(2*(z-1)/(p-z)))


@cache
def pool(bits):
    upper = 255 if bits < 167 else 511
    positive = [1,2]
    for limit,start in ((upper,3), (26 if bits>=145 else 0,6)):
        for k in range(start,limit+1,2):
            if all(k % (v*v) for v in range(2,math.isqrt(k)+1)):
                positive.append(k)
    return positive


class Reference:
    def __init__(self, n, fb, refine):
        self.n, self.fb, self.refine = n,fb,refine
        self.bits = n.bit_length()
        self.character = {}
        self.scores = {}

    def score(self, mode, k, count):
        key = (k,count)
        if key not in self.scores:
            logw = moment = -math.log(abs(k))/2
            r = (k*self.n) % 8
            logw += {1:3,5:1}.get(r,0.5)*math.log(2)
            z = 2**0.25
            moment += 4*math.log(z*z/(2-z) if r==1 else (1+z*z)/2 if r==5 else (1+z)/2)
            if k<0:
                logw -= 1.12565524633589
                moment -= 1.2080321333
            accepted = 0
            for p in PRIMES:
                if abs(k) % p == 0:
                    wl, _, wt, _ = weights(p)
                else:
                    if p not in self.character:
                        self.character[p] = pow(self.n % p,(p-1)//2,p)
                    chi = self.character[p]
                    if chi == 0 or symbol(k,p) != chi:
                        continue
                    _, wl, _, wt = weights(p)
                logw += wl
                moment += wt
                accepted += 1
                if accepted == count:
                    break
            if accepted != count:
                raise ValueError('reference prime table insufficient for this score depth')
            # A diagnostic control applies the uniform-numerator formula to
            # signed candidates while leaving mainline's physical window intact.
            raw = moment
            if r == 1:
                raw += 4*math.log((1+z**3/(2-z))/2)-4*math.log(z*z/(2-z))
            self.scores[key] = logw, moment, raw
        return self.scores[key][{'stock':0,'log':0,'positive':1,'quarter':1,'raw':2}[mode]]

    def choose(self, mode):
        ins = pool(self.bits)
        candidates = ins + [-v for v in ins] if mode in ('log','quarter','raw') else list(ins)
        idx = {v:i for i,v in enumerate(candidates)}
        def rank(allowed, depth):
            return sorted(allowed,key=lambda k:(-self.score(mode,k,depth),idx[k]))
        if self.bits < 145:
            initial = min(self.fb,max(1,self.fb//20))
            order = rank(candidates,initial)
            refined = min(self.fb,max(1,self.fb//self.refine)) if self.refine else initial
            return rank(order[:5],refined)[0] if refined>initial else order[0]
        d1,d2,d3 = (min(self.fb,limit,max(floor,self.fb//divisor))
                    for limit,floor,divisor in ((64,32,40),(512,128,12),(2000,1,3)))
        m1 = rank(candidates,d1)[:12 if self.bits>=167 else 8]
        m2 = rank(m1,d2)
        cut = self.score(mode,m2[2],d2)-0.05
        finalists = [k for k in m2 if self.score(mode,k,d2)>=cut]
        return rank(finalists,d3)[0]


def chooser(path):
    lib = ctypes.CDLL(str(path.resolve()))
    check = lib.native_choice
    check.argtypes = [ctypes.c_char_p,ctypes.POINTER(ctypes.c_int),ctypes.POINTER(ctypes.c_uint),
                      ctypes.POINTER(ctypes.c_uint)]
    check.restype = ctypes.c_int
    return check


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--mount',type=Path,default=Path('/private/tmp/qs-mainline-moment'))
    cli.add_argument('--panel',type=Path,default=HERE.parent/'wider_sign/moment-inputs.tsv')
    cli.add_argument('--output',type=Path,default=HERE/'theory_choices.tsv')
    cli.add_argument('--all',action='store_true',help='include every row of the indicated panel')
    args=cli.parse_args()
    with args.panel.open() as f:
        panel=list(csv.DictReader(f,delimiter='\t'))
    if not args.all:
        panel=[r for r in panel if int(r['index'])<3 and r['group']=='unconditional']
    candidates=dict.fromkeys(r['n_hex'] for r in panel)
    for bits in (132,144,145,146,166,167,168,192):
        candidates[f'{(1 << (bits-1))+411:x}']=None
    api={mode:chooser(args.mount/mode/'retained.dylib') for mode in MODES}
    rows=[]
    for hn in candidates:
        n=int(hn,16)
        choices={}
        settings={}
        for mode,query in api.items():
            k,fb,refine=ctypes.c_int(),ctypes.c_uint(),ctypes.c_uint()
            assert query(hn.encode(),ctypes.byref(k),ctypes.byref(fb),ctypes.byref(refine))==1
            choices[mode]=k.value
            settings[mode]=(fb.value,refine.value)
        assert len(set(settings.values()))==1
        fb,refine=settings['stock']
        ref=Reference(n,fb,refine)
        for mode in MODES:
            expected=ref.choose(mode)
            if choices[mode]!=expected:
                raise AssertionError((hn,mode,choices[mode],expected,fb,refine))
        raw=ref.choose('raw')
        rows.append(dict(n_hex=hn,bits=n.bit_length(),fb=fb,refine_divisor=refine,
                         **choices,uniform_numerator_signed=raw))
    with args.output.open('w') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
    print(len(rows),'inputs,',4*len(rows),'native winners confirmed;',
          sum(r['quarter']!=r['uniform_numerator_signed'] for r in rows),'raw-Q differences')


if __name__=='__main__':
    main()
