"""Independent exact CRT and root-table tests, with an exhaustively scanned small domain."""
from collections import Counter
from itertools import combinations
import json
from math import gcd,prod
from pathlib import Path

HERE=Path(__file__).resolve().parent
PRIMES=(3,5,7,11,13,17,19)
MASK=2**32-1


def batch(units,p):
    if not units: return []
    prefixes=[units[0]%p]
    for u in units[1:]: prefixes.append(prefixes[-1]*u%p)
    inv=pow(prefixes[-1],-1,p)
    out=[0]*len(units)
    for i in range(len(units)-1,0,-1):
        out[i]=prefixes[i-1]*inv%p
        inv=inv*units[i]%p
    out[0]=inv
    return out


def convert(p,ell,v):
    numerator=1+(p-v)*ell
    quotient,rem=divmod(numerator,p)
    assert rem==0 and 1<=quotient<ell and (quotient*p)%ell==1
    wrapping=(numerator*pow(p,-1,2**32)) & MASK
    assert wrapping==quotient
    return quotient


def inverse_rows(chosen,columns):
    by_p={}
    for p in chosen:
        # Full FB row, suitable for reuse by a later family choosing other primes.
        remaining=[ell for ell in columns if ell!=p]
        vs=batch(remaining,p)
        by_p[p]={ell:convert(p,ell,v) for ell,v in zip(remaining,vs)}
    return by_p


def half(x,ell):
    return (x+(x%2)*ell)//2


def check_family(K,d,chosen,fb,S,M,c):
    A=prod(chosen);DA=d*A
    gammas=[]
    for p in chosen:
        g=S[p]*pow(A//p,-1,p)%p
        gammas.append(min(g,p-g))
    H=[g*(A//p) for p,g in zip(chosen,gammas)]
    delta=int(d==2 and sum(H)%2==0)
    B=sum(H)+delta*A
    c["families"]+=1
    c[f"d{d}_delta{delta}"]+=1
    table=inverse_rows(chosen,fb)
    origins={}
    shift={}
    for ell in (2,*fb):
        if ell==2:
            roots=[0,1] if d==2 else [((B*B-K)//DA+M)%2]
            shift[ell]=[0]*(len(chosen)-1)
        elif ell in chosen:
            C=(B*B-K)//DA
            roots=[(M-C*pow(2*B,-1,ell))%ell]
            j=chosen.index(ell)
            invP=pow(DA//ell,-1,ell)
            corr=[]
            for i,h in enumerate(H[:-1]):
                if i==j:
                    assert (h*h-K)%ell==0
                    corr.append((h*h-K)//ell*pow(h,-1,ell)*invP%ell)
                else:
                    assert h%ell==0
                    corr.append(2*(h//ell)*invP%ell)
            shift[ell]=corr
        else:
            us=[table[p][ell] for p in chosen]
            invDA=prod(us)%ell
            center=(delta+sum(g*u for g,u in zip(gammas,us)))%ell
            if d==2: invDA,center=half(invDA,ell),half(center,ell)
            assert invDA==pow(DA,-1,ell) and center==B*invDA%ell
            roots=sorted({(M-center+s*invDA)%ell for s in (S[ell],-S[ell])})
            shift[ell]=[(2//d)*g*u%ell for g,u in zip(gammas[:-1],us[:-1])]
            assert shift[ell]==[2*h*invDA%ell for h in H[:-1]]
            c["ordinary_columns"]+=1
            if S[ell]==0: c["ramified_ordinary_columns"]+=1
        origins[ell]=roots
    for j in range(1<<(len(chosen)-1)):
        if j:
            bit=(j&-j).bit_length()-1
            sign=1 if (j^(j>>1))&(1<<bit) else -1
            B-=sign*2*H[bit]
            for ell,rr in origins.items():
                origins[ell]=sorted((r+sign*shift[ell][bit])%ell for r in rr)
        C,rem=divmod(B*B-K,DA)
        assert rem==0
        c["gray_polynomials"]+=1
        for ell,rr in origins.items():
            scanned=[r for r in range(ell) if (DA*(r-M)**2+2*B*(r-M)+C)%ell==0]
            assert rr==scanned,(K,d,chosen,j,ell,rr,scanned)
            c["root_sets_vs_exhaustive_scan"]+=1


def main():
    c=Counter()
    for K in range(-24,25):
        if K==0: continue
        S={}
        for p in PRIMES:
            choices=[s for s in range(p) if (s*s-K)%p==0]
            if choices: S[p]=choices[0]
        fb=sorted(S)
        eligible=[p for p in fb if S[p]]
        for q in range(1,min(len(eligible),3)+1):
            for chosen in combinations(eligible,q):
                for d in ([1,2] if K%8==1 else [1]):
                    for M in (0,13):
                        check_family(K,d,chosen,fb,S,M,c)
    # Toggle all ordinary Gray signs in the family above, and separately stress
    # arbitrary first-root representatives for the reciprocal itself.
    near=(3,5,17,65537,2147483647,4294967279,4294967291)
    for p in near:
        ells=[ell for ell in near if p!=ell and gcd(p,ell)==1]
        vals=batch(ells,p)
        assert all(convert(p,ell,v)==pow(p,-1,ell) for ell,v in zip(ells,vals))
        c["wide_pairs"]+=len(ells)
    # The conversion is a Bezout identity for arbitrary coprime words, including composite inputs.
    for p in range(3,128,2):
        for ell in range(2,128):
            if gcd(p,ell)==1:
                convert(p,ell,pow(ell,-1,p))
                c["coprime_word_pairs"]+=1
    assert c["d2_delta1"] and c["d2_delta0"] and c["ramified_ordinary_columns"]
    result=dict(domain=dict(K="-24 through 24 except 0",primes=PRIMES,selected="all eligible subsets of size 1 to 3",
                            gray="all 2^(q-1) native signs",d="always 1, also 2 when K=1 mod 8",M=[0,13]),
                counts=dict(c))
    (HERE/"root_math.json").write_text(json.dumps(result,indent=2)+"\n")
    print(dict(c))


if __name__=="__main__":
    main()
