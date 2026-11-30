"""Enumerate formal local lifts and all finite affine lines, independently of factors."""
from collections import Counter
import json
from pathlib import Path


def run(n, m, sigma, ell):
    mod=m*m*ell
    b0=(n*pow(sigma,-2,m))%m
    pairs=((1,b0),(2,2*b0+m))
    tau=[(a*n*pow(sigma,-1,m*m)+b*sigma)%(m*m) for a,b in pairs]
    tau_q=n*pow(sigma,-1,m)%m
    v=[]
    for k in range(ell):
        p=sigma+m*k
        q=n*pow(p,-1,mod)%mod
        z=[]
        for (a,b),t in zip(pairs,tau):
            assert (a*q+b*p-t)%(m*m)==0
            z.append(((a*q+b*p-t)//(m*m))%ell)
        r=((q-tau_q)//m)%ell
        assert r==(((n-sigma*tau_q)//m)*pow(sigma,-1,ell)-n*pow(sigma,-2,ell)*k)%ell
        v.append((k,*z,r))
    c=(v[0][2]-2*v[0][1])%ell
    assert all((y-2*x-c)%ell==k for k,x,y,r in v)
    assert len({r for k,x,y,r in v})==ell
    hist=Counter()
    for a,b in [(1,b) for b in range(ell)]+[(0,1)]:
        sizes=Counter((a*x+b*y)%ell for k,x,y,r in v)
        hist.update(sizes[t] for t in range(ell))
    assert hist=={0:ell*(ell-1)//2,1:2*ell,2:ell*(ell-1)//2}
    return dict(N=n,m=m,sigma=sigma,ell=ell,basis=pairs,constant=c,
                points_k_u_v_cofactor_digit=v,points_per_line_histogram=dict(sorted(hist.items())))


if __name__=="__main__":
    out=[run(221,15,13,5),run(437,21,19,7),run(899,33,29,11)]
    p=Path(__file__).with_name("slice_check.json")
    p.write_text(json.dumps(out,indent=2)+"\n")
    print([(r["ell"],r["points_per_line_histogram"]) for r in out])
