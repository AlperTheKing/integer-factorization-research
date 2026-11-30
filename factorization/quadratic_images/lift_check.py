"""Exact images of the local HH index and exhaustive two-class translations."""
import csv
from hashlib import sha256
from math import gcd
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
PRIMES = (3,5,7,11,13,17,19,23,29,31)

def lift_root(n,power,prime,start):
    """Unique root of u^2=n over the specified nonzero mod-prime root."""
    u = start % prime
    D = prime
    while D < power:
        assert (u*u-n) % D == 0
        u += D * ((n-u*u)//D * pow(2*u,-1,prime) % prime)
        D *= prime
    assert D==power and (u*u-n)%D==0
    return u

def square_count(p,h):
    if h <= 0:
        return 1
    return 1 + (p-1)*sum(p**(h-1-2*j) for j in range((h+1)//2))//2

def local_index_fixture(p,h,m,N,a,sigma):
    q = p**h
    if gcd(a*N*sigma,m)!=1:
        return 0
    b = a*N*pow(sigma*sigma,-1,m)%m + m
    assert gcd(b,p)==1
    # Compute the actual unrounded index directly at precision m^2 * p^h.
    high=m*m*q
    tau=(a*N*pow(sigma,-1,high)+b*sigma)%(m*m)
    J=[]
    for t in range(q):
        w=sigma+m*t
        z=(a*N*pow(w,-1,high)+b*w)%high
        assert (z-tau)%(m*m)==0
        J.append((z-tau)//(m*m))
    unit=m
    pe=1
    while unit%p==0:
        unit//=p
        pe*=p
    precision=q*pe
    u=lift_root(a*N*pow(b,-1,precision)%precision,precision,p,sigma)
    assert (u-sigma)%pe==0
    v=(u-sigma)//pe*pow(unit,-1,q)%q
    A=b*pow(u,-1,q)%q
    d=m*pow(u,-1,q)%q
    changes=set()
    for t,j in enumerate(J):
        x=(t-v)%q
        root=lift_root(pow(1+d*x,-1,q),q,p,1)
        z=x*root%q
        changes.add(z)
        assert (j-J[v]-A*z*z)%q==0
    assert len(changes)==q and len(set(J))==square_count(p,h)
    return q

def main():
    rows=[]
    fixtures=points=shifts=0
    for p in PRIMES:
        h=1
        while p**h <= 2500:
            q=p**h
            square={t*t%q for t in range(q)}
            assert len(square)==square_count(p,h)
            eta=next(k for k in range(2,p) if pow(k,(p-1)//2,p)==p-1)
            left=sum(1<<x for x in square)
            opp=sum(1<<(eta*x%q) for x in square)
            word=(1<<q)-1
            best=-1
            for shift in range(q):
                shifted=((opp<<shift)|(opp>>(q-shift))) & word
                actual=q-(left|shifted).bit_count()
                if shift%p==0:
                    assert actual<=q//p
                else:
                    sign=1 if pow(shift,(p-1)//2,p)==1 else -1
                    neg=sign if p%4==1 else -sign
                    d0=square_count(p,h-2)
                    expected=(q//p)*((p-1+sign-neg)//4)
                    expected+=((neg==1)+(sign==-1))*(q//p-d0)
                    assert expected==actual
                best=max(best,actual)
            d0=square_count(p,h-2)
            L=q//p
            if h==1:
                predicted=(p-(1 if p%4==1 else -1))//4
            elif p%4==1:
                predicted=(p+3)*L//4-d0
            else:
                predicted=(p+5)*L//4-2*d0
            assert best==predicted
            for m in (p,2*p,p*p):
                for N,a,sigma in ((35,1,1),(143,2,5),(247,3,7),(323,5,11)):
                    count=local_index_fixture(p,h,m,N,a,sigma)
                    fixtures+=bool(count)
                    points+=count
            rows.append(dict(prime=p,h=h,modulus=q,single_image=len(square),
                best_universal_forbidden=best,allowed=q-best,allowed_fraction=(q-best)/q))
            shifts+=q
            h+=1
    target=HERE/"lift_sizes.tsv"
    with target.open("w") as fp:
        out=csv.DictWriter(fp,rows[0],delimiter="\t",lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    record=dict(prime_powers=len(rows),translated_images=shifts,HH_fixtures=fixtures,
        actual_index_values=points,hashes={p.name:sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),target)})
    (HERE/"lift_check.json").write_text(json.dumps(record,indent=2)+"\n")
    print(record)
if __name__=="__main__":
    main()
