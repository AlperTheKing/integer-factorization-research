"""Compare full-width Montgomery residues and every bounded decision with Python integers."""
import argparse
import ctypes
from math import gcd
from pathlib import Path
from random import Random


def reference(n,budget):
    if budget==0 or n<4: return 0
    if n%2==0: return 2
    y,span=2,1
    while budget:
        anchor=y
        window=min(span,budget)
        budget-=window
        while window:
            take=min(64,window)
            window-=take
            product=1
            diffs=[]
            for _ in range(take):
                y=(y*y+1)%n
                diffs.append(abs(y-anchor))
                product=product*diffs[-1]%n
            d=gcd(product,n)
            if d==n:
                d=next((g for v in diffs if 1<(g:=gcd(v,n))<n),0)
            if 1<d<n:
                return min(d,n//d)
        span*=2
    return 0


def main(path):
    lib=ctypes.CDLL(str(path))
    word=ctypes.c_uint64
    lib.rho_shape_math.argtypes=[word]*6+[ctypes.POINTER(word)]
    lib.rho_shape_divisor.argtypes=[word,word,ctypes.c_uint32]
    lib.rho_shape_divisor.restype=word
    nmask=(1<<64)-1
    pair=lambda n:[n>>64,n&nmask]
    rng=Random(671351)
    arith=0
    for width in (2,8,31,63,64,65,95,96,111,112,126,127,128):
        hi=(1<<width)-1
        moduli={hi,hi-2 if hi>3 else 3,hi//2+2}
        moduli.update(rng.getrandbits(width) | 1 | (1<<(width-1)) for _ in range(100))
        for n in moduli:
            assert n%2 and n>=3
            inverse=pow(1<<128,-1,n)
            pairs=[(0,0),(0,n-1),(1,n-1),(n-1,n-1),(n-2,n-1)]
            pairs.extend((rng.randrange(n),rng.randrange(n)) for _ in range(25))
            for x,y in pairs:
                out=(word*6)()
                lib.rho_shape_math(*pair(n),*pair(x),*pair(y),out)
                got=[(out[i]<<64)|out[i+1] for i in (0,2,4)]
                assert got==[x*y*inverse%n,(x+y)%n,gcd(n,x)],(n,x,y,got)
                arith+=1
    walks=0
    for n in [*range(1,250),2**128-1,2**127-1,*[rng.getrandbits(i)|1 for i in range(64,129)]]:
        for budget in (0,1,7,63,127,511,2047):
            assert lib.rho_shape_divisor(*pair(n),budget)==reference(n,budget),(n,budget)
            walks+=1
    print(f"{arith} arithmetic triples and {walks} bounded walks verified.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("lib",type=Path)
    main(p.parse_args().lib)
