"""Construct and independently replay explicit square dependencies for both earlier endpoints."""
from hashlib import sha256
import json
from math import gcd,isqrt,prod
from norm_pairs import ARCH,HERE,data


def raw_mask(f,columns):
    return sum(1<<columns[p] for p,e in f.items() if e%2)


def quotient_mask(q,base,columns):
    value=abs(q);mask=(1<<columns[-1]) if q<0 else 0
    if not value:return None
    for p in base:
        while value%p==0:
            value//=p
            mask^=1<<columns[p]
        if value==1:break
    return mask if value==1 else None


def points(d,u,r,height):
    pairs=set()
    for y in range(1,height+1):
        limit=isqrt(d*y*y)
        for z in {u*y%r,-u*y%r}:
            block=limit//r
            local=[r*(block+j)+z for j in (-2,-1,0,1,2)]
            a=max(x for x in local if x<=limit);b=min(x for x in local if x>limit)
            for x in [a,b]:
                if gcd(x,y)==1:pairs.add((abs(x),y))
    pairs.discard((abs(u),1))
    return sorted(pairs)


def independent(n,k,rows,h,target):
    d=k*n
    base=sorted({p for r in rows for p in r[5] if p>1})
    cols={p:i for i,p in enumerate([-1,*base])}
    pivots={};anchors={};library=[]

    def append(label,pos,left,right,mask):
        assert (left*left-right)%n==0
        chosen=1<<len(library)
        library.append((label,pos,left%n,right))
        while mask:
            j=mask.bit_length()-1
            if j not in pivots:
                pivots[j]=mask,chosen
                return None
            m,s=pivots[j];mask^=m;chosen^=s
        selected=[r for idx,r in enumerate(library) if chosen>>idx&1]
        square=prod(r[3] for r in selected)
        assert square>0
        y=isqrt(square)
        assert y*y==square
        x=prod(r[2] for r in selected)%n
        assert x*x%n==square%n and gcd(y,n)==1
        z=x*pow(y,-1,n)%n
        if z in (1,n-1):return None
        assert z*z%n==1 and max(r[1] for r in selected)==target
        return dict(position=pos,verified_norm_square_bits=square.bit_length(),
                    left_mod_n=f"{x:x}",sqrt_mod_n=f"{y%n:x}",rows=[r[0] for r in selected])

    for seq,where,u,r,s,f,tail in rows:
        if where>target:break
        if r==1:
            answer=append(["full",seq],where,u,s,raw_mask(f,cols))
        elif r in anchors:
            prev_seq,v,v_rhs,v_mask=anchors[r]
            answer=append(["pair",prev_seq,seq],where,u*v*pow(r,-1,n),s*v_rhs,raw_mask(f,cols)^v_mask)
        else:
            fmask=raw_mask(f,cols)
            anchors[r]=seq,u,s,fmask
            if tail!={r:1} or gcd(r,2*d)!=1:continue
            answer=None
            for x,y in points(d,u,r,h):
                q,rem=divmod(x*x-d*y*y,r)
                assert rem==0
                mask=quotient_mask(q,base,cols)
                if mask is None or gcd(x,n)!=1:continue
                answer=append(["fresh",seq,x,y],where,u*x*pow(r,-1,n),s*q,mask^fmask)
                if answer:break
        if answer:
            assert where==target
            return answer
    raise AssertionError("Independent endpoint not reproduced")


def main():
    audit=json.loads((HERE/"norm_audit.json").read_text())
    assert sha256(ARCH.read_bytes()).hexdigest()==audit["source_sha256"]
    rows=data()
    proofs=[]
    for s in audit["streams"]:
        end=s["first_productive"]
        if end["4"]>=end["0"]:continue
        n=int(s["n_hex"],16);k=s["k"]
        proofs.append(dict(n_hex=s["n_hex"],k=k,unaugmented=end["0"],
                           certificate=independent(n,k,rows[n,k],4,end["4"])))
    assert len(proofs)==2
    # Equal residual 15 with mixed local orientations (an exception to binary conjugation).
    assert (1**2-91)%15==(4**2-91)%15==0 and gcd(1-4,15)==3 and gcd(1+4,15)==5
    (HERE/"norm_witnesses.json").write_text(json.dumps(proofs,indent=2)+"\n")
    print([(a["certificate"]["position"],len(a["certificate"]["rows"])) for a in proofs])


if __name__=="__main__":main()
