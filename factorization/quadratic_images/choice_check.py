"""Certify an attained coefficient-sign obstruction in a regular two-dimensional lattice."""
from fractions import Fraction
from itertools import product
import json
from math import gcd, isqrt, prod, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIMES = (11, 13, 17, 19)
M, M0 = prod(PRIMES), 31
P, Q = 100000007, 143185911131579

def prime(n):
    return n > 2 and n % 2 == 1 and all(n % d for d in range(3,isqrt(n)+1,2))

def signature(a):
    return tuple(0 if a%l==0 else (1 if pow(a,(l-1)//2,l)==1 else -1) for l in PRIMES)

def main():
    assert all(prime(x) for x in (*PRIMES,P,Q)) and P<Q
    n=P*Q;x=M*M0
    sigma=P%M
    eta=n*pow(sigma,-2,M)%M
    sigma0=1
    while (stop:=((M0+1)*sigma0+M0-1)//M0)<=P:
        sigma0=stop
    assert sigma0<=P and P*M0<(1+M0)*sigma0
    g2=Fraction(sigma0**2*x,n)
    det=n*x*sigma0**2
    def norm2(a,b):
        assert (b-eta*a)%M==0
        return (n*a)**2+(M0*(sigma0**2*b-n*a))**2
    def nearest(a):
        base=a*eta
        k=(n*a-base*sigma0**2)//(M*sigma0**2)
        opts=[base+z*M for z in (k,k+1)]
        return min(opts,key=lambda b:norm2(a,b))
    distances={}
    for a_abs in range(1,31):
        for a in (a_abs,-a_abs):
            if gcd(a,M)==1:
                distances.setdefault(signature(a),a)
    assert set(distances)==set(product((-1,1),repeat=4))
    wanted=signature(Q)
    assert wanted==(-1,1,1,1) and abs(distances[wanted])==30
    # Once N^2 a^2 exceeds our current best there is no competing (a,b).
    starter=distances[wanted]
    budget=norm2(starter,nearest(starter))
    cutoff=isqrt(budget)//n
    winners=[]
    for a in range(-cutoff,cutoff+1):
        if signature(a)==wanted:
            b=nearest(a)
            winners.append((norm2(a,b),a,b))
    minimum,a,b=min(winners)
    assert all(c==1 for c in signature(a*n*pow(sigma,-3,M)))
    easy_b=nearest(1)
    # Finite difference gives an independent width bound for samples in the same residue class.
    x0=sigma0+(sigma-sigma0)%M
    last=((M0+1)*sigma0-1)//M0
    d=M*((last-x0)//(2*M))
    points=(x0,x0+d,x0+2*d)
    assert d>0 and all(z%M==sigma and z<=last for z in points)
    vals=[Fraction(a*n,z)+b*z for z in points]
    diff=vals[0]+vals[2]-2*vals[1]
    assert diff==Fraction(2*a*n*d*d,prod(points))
    result=dict(m=M,m0=M0,selected_primes=PRIMES,p=P,q=Q,N=n,sigma=sigma,sigma0=sigma0,
          eta=eta,g_squared=str(g2),desired_signs_of_a=wanted,minimum_abs_a=abs(distances[wanted]),
          least_by_signature={",".join(map(str,k)):v for k,v in sorted(distances.items())},
          min_normalized_norm_squared=str(Fraction(minimum,det)),min_normalized_norm=sqrt(minimum/det),
          vector=[a,b],full_exhaustion_max_abs_a=cutoff,
          independent_normalized_norms=[sqrt(norm2(1,easy_b)/det),sqrt(norm2(0,M)/det)],
          residue_finite_difference_points=points,minimum_range_f_over_m_squared=str(abs(diff)/(2*M*M)))
    (HERE/"choice_check.json").write_text(json.dumps(result,indent=2)+"\n")
    print("min |a|",abs(distances[wanted]),"min normalized norm",result["min_normalized_norm"],
          "short basis",result["independent_normalized_norms"])
if __name__=="__main__":main()
