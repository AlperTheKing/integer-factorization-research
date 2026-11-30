"""Verify physical polynomial valuation counts and continuous quarter-moment scales."""
import collections
import json
import math
from pathlib import Path

HERE=Path(__file__).resolve().parent


def shape(s, sign):
    # Substitute w=1-u^-2 above the positive singularity or w=u²/(1+u²)
    # on the negative interval. Integrate (1-w)^(-5/4) term by term.
    if sign>0:
        z=1-1/(s*s)
        offset=math.gamma(0.5)*math.gamma(0.75)/(2*math.gamma(1.25))
        a=0.75
    else:
        z=s*s/(1+s*s)
        offset=0.0
        a=0.5
    term=z**a/a
    terms=[term]
    j=0
    while term*z/(1-z)>2e-15:
        term*=z*(j+1.25)*(j+a)/((j+1)*(j+a+1))
        terms.append(term)
        j+=1
    return offset+0.5*math.fsum(terms)


def optimum(sign):
    lo,hi=1.000001,5.0
    for _ in range(55):
        s=(lo+hi)/2
        g=s*(s*s-sign)**(-0.25)-0.75*shape(s,sign)
        if g>0:
            lo=s
        else:
            hi=s
    s=(lo+hi)/2
    return s,4*math.log(s**(-0.75)*shape(s,sign))


def main():
    two=collections.Counter()
    odd=collections.Counter()
    sign_cases=collections.Counter()
    physical=0
    for k in (-13,-10,-7,-5,-3,-2,-1,1,2,3,5,7,10,13):
        D=k*101*131
        d=2 if D%8==1 else 1
        for A in (5,7,11,13,17,19,23,29):
            if D%A==0:
                continue
            roots=[b for b in range(d*A) if (b*b-D)%(d*A)==0 and (d==1 or b%2==1)]
            for b in roots:
                sign_cases[k>0,d]+=1
                C=(b*b-D)//(d*A)
                def poly(x):
                    return (d*A*x+2*b)*x+C
                for x in range(-20,20):
                    u=d*A*x+b
                    q=poly(x)
                    assert q*d*A==u*u-D
                    assert d!=2 or (u%2==1 and q%4==0)
                    physical+=1
                for j in range(1,11):
                    mod=2**j
                    count=sum(poly(x)%mod==0 for x in range(mod))
                    if D%8==1:
                        expected=mod if j<=2 else 4
                    elif D%8==5:
                        expected=mod//2 if j<=2 else 0
                    else:
                        expected=mod//2 if j==1 else 0
                    assert count==expected,(D,A,b,j,count,expected)
                    two[D%8,j]+=1
                for p in (3,5,7,11):
                    for j in (1,2,3):
                        if A==p:
                            expected=1
                            kind='selected_in_A'
                        elif D%p==0:
                            assert D%(p*p)!=0
                            expected=int(j==1)
                            kind='ramified'
                        else:
                            expected=2 if pow(D,(p-1)//2,p)==1 else 0
                            kind='split' if expected else 'inert'
                        mod=p**j
                        count=sum(poly(x)%mod==0 for x in range(mod))
                        assert count==expected,(D,A,b,p,j,count,expected)
                        odd[kind]+=1
    z=2**0.25
    two_scores={str(r):4*math.log(z*z/(2-z) if r==1 else (1+z*z)/2 if r==5 else (1+z)/2)
                for r in (1,2,3,5,6,7)}
    sp,ap=optimum(1)
    sm,am=optimum(-1)
    assert abs(sp-1.5553661061)<1e-9 and abs(sm-2.6807812258)<1e-9
    assert abs(ap-am-1.2080321333)<1e-9
    result=dict(positive_scale=sp,negative_scale=sm,negative_real_penalty=ap-am,
                two_scores=two_scores,raw_uniform_r1=4*math.log((1+z**3/(2-z))/2),
                dyadic_moduli=sum(two.values()),odd_moduli=dict(odd),physical_positions=physical,
                sign_stride_counts={f'{s}_{d}':v for (s,d),v in sign_cases.items()})
    (HERE/'theory_checks.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':
    main()
