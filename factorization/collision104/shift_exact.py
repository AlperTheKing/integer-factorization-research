"""Count factor-producing signed-grid collisions, including full-modulus aliases."""
from itertools import groupby
from math import gcd,isqrt,lcm
import sys

from shift_orders import inputs,orders,read
from shift_reach import exponent,floor_sum,local_events,stageone,weighted_inputs


def fs(n,d,a,b):
    k,a=divmod(a,d)
    m,b=divmod(b,d)
    return k*(n*(n-1)//2)+m*n+floor_sum(n,d,a,b)


def count(d,t,h,j):
    # Include both signs as separate triples, even if the actual slot coincides.
    return sum(fs(h,d,a,a)-fs(h,d,a,a-j-1) for a in (t,-t))


def units30(n):
    blocks,tail=divmod(n,30)
    return blocks*8+sum(x<=tail for x in (1,7,11,13,17,19,23,29))


def wheel_count(d,step,h):
    if gcd(d,30)!=1:
        return 0
    return units30((h*step+step//2)//d)-units30((step//2)//d)


def split(n,z,dp,dq,h,grid,wide=True):
    t=n-isqrt(4*n-1)
    common=lcm(dp,dq)
    if grid:
        def size(d): return count(d,t,h,h)
    else:
        step=30*h//4 if wide else 30
        centers=h if wide else (h*h+3)//4
        def size(d): return wheel_count(d,step,centers)
    if size(dp)+size(dq)>2*size(common):
        return True
    # When all individual signed events coincide, an exact integer sum remains
    # recoverable in a saturated row if j=h'*z is one of its colliding slots.
    if grid and z<=h:
        limit=h if z==0 else h//z
        return any(common//gcd(common,t+sign*z)<=limit for sign in (1,-1))
    return False


def validate(names):
    ods=orders()
    ns={n:(p,q) for _,_,p,q,n in inputs(holdout=True)}
    for name in names:
        checked=0
        for r in read(name):
            f=r["method"].split("-")
            if len(f)==1: continue
            n=int(r["n_hex"],16)
            p,q=ns[n]
            group=f[0]
            a,b=ods[p,group],ods[q,group]
            tree=f[1] in ("tree","chirp")
            kind=f[2] if tree else f[1]
            bound=int(f[3] if tree else f[2])
            h=int(f[-1]) if kind!="one" else 1
            stage=0
            success,stop=stageone(a,b,bound)
            e=exponent(bound)
            args=(n,p+q-isqrt(4*n-1)-1,a//gcd(a,e),b//gcd(b,e),h)
            if success: stage=1
            elif not stop:
                if kind in ("wheel","both") and split(*args,False,tree): stage=2
                elif kind in ("grid","both") and split(*args,True,tree): stage=3
            d=int(r["divisor_hex"],16)
            assert int(r["hit_a"])==stage and ((d in (p,q)) if stage else not d),r
            checked+=1
        print(name,checked,sep="\t")


def selfcheck():
    # Direct enumeration in arbitrary cyclic groups, including nonunit T.
    checks=0
    for d in range(1,42):
        for h in (4,8,16):
            for t in range(42):
                for grid,wide in ((True,True),(False,True),(False,False)):
                    exp=sum(x.bit_count() for x in local_events(d,t,h,grid,wide).values())
                    if grid:
                        got=count(d,t,h,h)
                    else:
                        step=30*h//4 if wide else 30
                        got=wheel_count(d,step,h if wide else (h*h+3)//4)
                    assert exp==got,(d,t,h,grid,wide,got,exp)
                    checks+=1
    print("signed_count_checks",checks,sep="\t")


def thresholds():
    ordinary,w=weighted_inputs()
    full=sum(w[n] for _,_,n in ordinary)
    ods=orders()
    print("bound","group","goal","minimum_dimension","splits","free_before","free_at",sep="\t")
    for bound in (64,256,1024):
        E=exponent(bound)
        pivots={k:[] for k in ("minus","lucas","either")}
        for p,q,n in ordinary:
            z=p+q-isqrt(4*n-1)-1
            first={}
            for group in ("minus","lucas"):
                a,b=ods[p,group],ods[q,group]
                ok,stop=stageone(a,b,bound)
                if ok: first[group]=0
                elif not stop:
                    dp,dq=a//gcd(a,E),b//gcd(b,E)
                    if dp==dq:
                        # Identical orders have identical signed-event sets for every H.
                        c=min(dp//gcd(dp,n-isqrt(4*n-1)+s*z) for s in (-1,1))
                        first[group]=max(c,c*z)
                    else:
                        hi=1
                        while not split(n,z,dp,dq,hi,True): hi*=2
                        lo=0
                        while hi-lo>1:
                            m=(hi+lo)//2
                            if split(n,z,dp,dq,m,True): hi=m
                            else: lo=m
                        first[group]=hi
                if group in first: pivots[group].append((first[group],w[n]))
            if first: pivots["either"].append((min(first.values()),w[n]))
        for group,events in pivots.items():
            rest=full
            hits=0
            for h,g in groupby(sorted(events),key=lambda x:x[0]):
                block=list(g); old=rest
                hits+=len(block); rest-=sum(x[1] for x in block)
                for goal in (2,10,20):
                    if goal*old>full>=goal*rest:
                        s=full/rest if rest else float("inf")
                        print(bound,group,goal,h,hits,f"{full/old:.6f}",f"{s:.6f}",sep="\t")


if __name__=="__main__":
    if sys.argv[1:]==["thresholds"]: thresholds()
    else:
        selfcheck()
        validate(sys.argv[1:])
