"""Exercise actual same-prime and opposite-prime events, including saturation."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import gcd,isqrt
from coverage import Local,analyze,direct,fcharacter,ladder,potential


def local(A,x,p):
    if not (fcharacter(A,x)*(A*A-4))%p:
        return None
    a24=(A+2)*pow(4,-1,p)%p
    point=(x.numerator%p,x.denominator%p)
    limit=p+1+2*isqrt(p)+2
    order=next(i for i in range(1,limit+1) if not ladder(point,i,a24,p)[1])
    halfzero=order%2==0 and ladder(point,order//2,a24,p)[0]==0
    sign=pow(fcharacter(A,x)%p,(p-1)//2,p)
    return Local(p,1 if sign==1 else -1,order,halfzero,0)


if __name__=="__main__":
    examples={}
    counts=Counter()
    for A in (5,9):
        for x in map(Fraction,(2,3,4)):
            locals=[v for p in range(5,103)
                    if all(p%d for d in range(2,isqrt(p)+1)) and (v:=local(A,x,p))]
            for M in (1,6,60):
                for lp,lq in combinations(locals,2):
                    ev,f,_,_,hp,hq,sat=analyze(lp,lq,M)
                    got=direct(lp.prime*lq.prime,A,x,M)
                    if got!=(ev,f):
                        raise ArithmeticError((A,x,M,lp,lq,ev,f,got))
                    kind=(ev,bool(f),hp and hq,sat)
                    counts[kind]+=1
                    if f or (hp and hq):
                        examples.setdefault(kind,(lp.prime,lq.prime,A,x,M,lp.order,lq.order,ev,f))
    print("exact local/projective matches",sum(counts.values()))
    for features,example in sorted(examples.items()):
        print(features,counts[features],example)
    if not (any(not factor and both and saturated for ev,factor,both,saturated in counts)
            and any(factor and both and saturated for ev,factor,both,saturated in counts)):
        raise ValueError("fixture failed to exercise required simultaneous saturation cases")
