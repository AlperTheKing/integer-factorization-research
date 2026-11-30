"""Order-based and independent modular-gcd coverage for public synthetic semiprimes."""
import argparse
import csv
from collections import Counter,defaultdict
from dataclasses import dataclass
from fractions import Fraction
from math import gcd,lcm,prod
from pathlib import Path
from statistics import median

OFFSETS=(1,7,11,13)
INDICES=tuple(range(2,52))
MULTIPLES=OFFSETS+tuple(30*i for i in INDICES)
BOUNDS=(64,128)
STAGE1={b:lcm(*range(1,b+1)) for b in BOUNDS}


def jacobi(x,n):
    a=x%n; sign=1
    while a:
        while not a%2:
            a//=2
            if n%8 in (3,5):sign=-sign
        a,n=n,a
        if a%4==n%4==3:sign=-sign
        a%=n
    return sign if n==1 else 0


def fcharacter(A,x):
    a,d=x.numerator,x.denominator
    return d*a*(a*a+A*a*d+d*d)


@dataclass(frozen=True)
class Local:
    prime:int
    sign:int
    order:int
    halfzero:bool
    card:int


def flags(order,scalar,halfzero):
    r=scalar%order
    return (r==0, r!=0 and not 2*r%order and halfzero)


def potential(local,M):
    # Describe independently everything one prime could contribute before gcd pairing.
    r=local.order//gcd(local.order,M)
    z,x=flags(local.order,M,local.halfzero)
    sz,sx=flags(local.order,30*M,local.halfzero)
    inf=tuple(not t%r for t in MULTIPLES)
    coll=tuple((not (30*i-j)%r or not (30*i+j)%r) and j%r!=0 and 30*i%r!=0
               for i in INDICES for j in OFFSETS)
    return r,z,x,sz,sx,inf,coll


def analyze(lp,lq,M):
    a,b=(potential(local,M) for local in (lp,lq))
    ap=any(a[1:5]) or any(a[5]) or any(a[6])
    aq=any(b[1:5]) or any(b[5]) or any(b[6])
    def event(name,index):
        d=lp.prime if a[index] else lq.prime
        return name,d
    for index,tag in ((1,"s1_z"),(2,"s1_x")):
        if a[index]!=b[index]:return *event(tag,index),a[0],b[0],ap,aq,False
    if (a[1] and b[1]) or (a[2] and b[2]):
        return "s1_global",0,a[0],b[0],ap,aq,True
    saturation=any(a[j] and b[j] for j in (3,4))
    for index,tag in ((3,"stride_z"),(4,"stride_x")):
        if a[index]!=b[index]:return *event(tag,index),a[0],b[0],ap,aq,saturation
    # Normalize only Zs that are nonzero modulo N; units are represented by
    # reduced affine pairs. A point infinite at both primes is skipped.
    zsingles=[(p,q) for p,q in zip(a[5],b[5]) if p!=q]
    saturation |= any(p and q for p,q in zip(a[5],b[5]))
    if zsingles:
        # n-product saturation is resolved by checking all individual Zs.
        d=lp.prime if zsingles[0][0] else lq.prime
        return "normalize_z",d,a[0],b[0],ap,aq,saturation or (any(p for p,q in zsingles) and any(q for p,q in zsingles))
    for start in range(0,len(a[6]),8*len(OFFSETS)):
        block=list(zip(a[6][start:start+32],b[6][start:start+32]))
        hp=any(x for x,y in block);hq=any(y for x,y in block)
        if hp or hq:
            saturation|=hp and hq
            for x,y in block:
                if x!=y:
                    return "collision",lp.prime if x else lq.prime,a[0],b[0],ap,aq,saturation
    return "miss",0,a[0],b[0],ap,aq,saturation


def dbl(P,A24,n):
    x,z=P
    aa=(x+z)**2%n;bb=(x-z)**2%n
    e=(aa-bb)%n
    return aa*bb%n,e*(bb+A24*e)%n


def add(P,Q,D,n):
    x,z=P;y,w=Q;xd,zd=D
    da=(x+z)*(y-w)%n
    cb=(x-z)*(y+w)%n
    return zd*((da+cb)%n)**2%n,xd*((da-cb)%n)**2%n


def ladder(P,m,A24,n):
    if m==0:return (1,0)
    lo,hi=P,dbl(P,A24,n)
    for bit in bin(m)[3:]:
        v=add(lo,hi,P,n)
        if bit=="0":lo,hi=dbl(lo,A24,n),v
        else:lo,hi=v,dbl(hi,A24,n)
    return lo


def direct(n,A,x,M):
    a,d=x.numerator,x.denominator
    for setup in (A*A-4,d,fcharacter(A,x)):
        f=gcd(setup,n)
        if 1<f<n:return "setup",f
        if f==n:return "miss",0
    A24=(A+2)*pow(4,-1,n)%n
    Q=ladder((a%n,d%n),M,A24,n)
    S=None
    for step in ("s1","stride"):
        if step=="stride":
            S=ladder(Q,30,A24,n)
        h,z=Q if step=="s1" else S
        for t,k in ((z,"_z"),(h,"_x")):
            f=gcd(t,n)
            if 1<f<n:return step+k,f
        if step=="s1" and (z==0 or h==0):
            return "s1_global",0
    babies=[ladder(Q,j,A24,n) for j in OFFSETS]
    giants={1:S}
    for i in INDICES:
        if S[0]==0 or S[1]==0:
            g=ladder(Q,i*30,A24,n)
        elif i%2:
            g=add(giants[i//2],giants[i//2+1],S,n)
        else:
            g=dbl(giants[i//2],A24,n)
        giants[i]=g
    points=babies+[giants[i] for i in INDICES]
    nonzero=[z for xx,z in points if z]
    for h,z in points:
        if not z:
            f=gcd(h,n)
            if 1<f<n:return "normalize_z",f
    g=gcd(prod(nonzero),n)
    if g!=1:
        if g<n:return "normalize_z",g
        for z in nonzero:
            f=gcd(z,n)
            if 1<f<n:return "normalize_z",f
        raise ArithmeticError("saturated normalization without recoverable component")
    for start in range(0,len(INDICES),8):
        # When Z is a unit, the projective cross product and affine x-difference
        # have the same gcd with n. Skip infinity exactly as the native routine.
        delta=[(h*w-z*y)%n for i in INDICES[start:start+8] for h,z in [giants[i]] if z
               for y,w in babies if w]
        f=gcd(prod(delta),n)
        if 1<f<n:return "collision",f
        if f==n:
            for v in delta:
                f=gcd(v,n)
                if 1<f<n:return "collision",f
    return "miss",0


def load_orders(paths):
    allrows=defaultdict(dict)
    for path in paths:
        with path.open() as f:
            for r in csv.DictReader(f,delimiter="\t"):
                key=(r["n_hex"],int(r["A"]),Fraction(r["x"]))
                p=int(r["prime"])
                if p in allrows[key]:
                    raise ValueError(("duplicate prime certificate",key,p))
                o=int(r["order"])
                half=r["half_x"]
                if o%2==0 and half=="-":raise ValueError("missing 2-torsion certificate")
                local=Local(p,int(r["sign"]),o,half=="0",int(r["card"]))
                if local.card%o or pow(fcharacter(key[1],key[2])%p,(p-1)//2,p)!=local.sign%p:
                    raise ArithmeticError("invalid local order or inconsistent Legendre character")
                for b in BOUNDS:
                    z,x=flags(o,STAGE1[b],local.halfzero)
                    zs,xs=flags(o,30*STAGE1[b],local.halfzero)
                    if [int(r[k+str(b)]) for k in ("s1_Z","s1_X","stride_Z","stride_X")]!=[z,x,zs,xs]:
                        raise ArithmeticError(("endpoint flags contradict point order",key,p,b))
                allrows[key][p]=local
    return allrows


def clocks(paths):
    ns={}
    for path in paths:
        with path.open() as f:
            for r in csv.DictReader(f,delimiter="\t"):
                if (r["method"],r["policy"])!=("classical","first-polynomial"):continue
                hx=r["n_hex"]
                if hx in ns:raise ValueError("duplicate historical timing")
                ns[hx]=median(list(map(int,r["wall_ns"].split(","))))
    return ns


def choices(n):
    x2=(5,Fraction(2))
    same=opp=None
    for x in range(3,32):
        j=jacobi(fcharacter(5,x2[1])*fcharacter(5,Fraction(x)),n)
        if j==-1 and opp is None:opp=x
        if j==1 and same is None:same=x
    if opp is None or same is None:raise ValueError("no Jacobi-sign selection")
    def five(vals):return [(5,Fraction(x)) for x in vals]
    table=next((x for d,x in ((-1,Fraction(-24,5)),(2,-3),(3,-2)) if jacobi(d,n)==-1),Fraction(-24,5))
    return {
        "base2":[x2],
        "table":five((2,table)),
        "rational_fixed":five((2,Fraction(-24,5))),
        "paired3":five((2,3)),
        "opposite":five((2,opp)),
        "same":five((2,same)),
        "curve9":[x2,(9,Fraction(2))],
        "rational3":five((2,Fraction(-24,5),-3)),
        "integer3":five((2,3,4)),
        "rational4":five((2,Fraction(-24,5),-3,-2)),
        "integer4":five((2,3,4,5)),
    }


def run(orders,labels,times,candidates,policies):
    cw=csv.writer(candidates,delimiter="\t",lineterminator="\n")
    pw=csv.writer(policies,delimiter="\t",lineterminator="\n")
    cw.writerow(("seed id bits n_hex B1 A x jacobi_vs_base twist_changes order_p order_q residual_p residual_q "
                 "local_hit_p local_hit_q event divisor saturated").split())
    pw.writerow(("seed id bits n_hex B1 policy first_A first_x extra_x attempts_used chosen_A chosen_x "
                 "event divisor verified_split classic_wall_ns").split())
    for hx,(seed,ident,bits,p,q) in labels.items():
        n=p*q
        if n!=int(hx,16) or hx not in times:raise ArithmeticError("missing or malformed known factors/time")
        base=orders[hx,5,Fraction(2)]
        allkeys=[(A,x) for h,A,x in orders if h==hx and (A==5 or A==9 and x==2)]
        for b,M in STAGE1.items():
            leg={}
            for A,x in sorted(allkeys):
                local=orders[hx,A,x]
                lp,lq=local[p],local[q]
                js=jacobi(fcharacter(5,Fraction(2))*fcharacter(A,x),n)
                changes=(lp.sign!=base[p].sign)+(lq.sign!=base[q].sign)
                if js!=(-1)**changes or js not in (-1,1):
                    raise ArithmeticError("Jacobi/Legendre mismatch")
                event,f,t1,t2,hp,hq,sat=analyze(lp,lq,M)
                ae,actual=direct(n,A,x,M)
                if (ae,actual)!=(event,f):raise ArithmeticError((hx,b,A,x,"order-vs-gcd",ae,actual,event,f))
                if f and (f not in (p,q) or n%f):raise ArithmeticError("bad split factor")
                leg[A,x]=event,f
                cw.writerow([seed,ident,bits,hx,b,A,x,js,changes,lp.order,lq.order,t1,t2,
                             int(hp),int(hq),event,f,int(sat)])
            methods=choices(n)
            # One free second choice after x=2. Ties choose the earliest-stage hit,
            # then lowest abscissa; this changes only which witness is recorded.
            candidates2=[(5,Fraction(x)) for x in range(3,32)]
            order=("s1_z","s1_x","stride_z","stride_x","normalize_z","collision")
            supported=[k for k in candidates2 if leg[k][1]]
            best=min(supported,key=lambda k:(order.index(leg[k][0]),k[1])) if supported else candidates2[0]
            methods["oracle_extra"]=[(5,Fraction(2)),best]
            for name,keys in methods.items():
                for idx,(A,x) in enumerate(keys,1):
                    event,f=leg[A,x]
                    if f:break
                pw.writerow([seed,ident,bits,hx,b,name,keys[0][0],keys[0][1],
                            "|".join(f"({aa},{xx})" for aa,xx in keys[1:]),idx,A,x,event,f,int(bool(f)),times[hx]])


def summarize(src,dest):
    grouped=defaultdict(list)
    for r in src:grouped[int(r["B1"]),r["policy"]].append(r)
    w=csv.writer(dest,delimiter="\t",lineterminator="\n")
    w.writerow(("seed B1 policy inputs splits first_attempt extra_attempt_splits misses direct_total_us "
                "direct_miss_us free_frontend_speedup_ceiling").split())
    for (b,name),rows in grouped.items():
        for seed in (*sorted({r["seed"] for r in rows}),"all"):
            panel=[r for r in rows if seed=="all" or r["seed"]==seed]
            hits=[r for r in panel if r["verified_split"]=="1"]
            cost=sum(float(r["classic_wall_ns"]) for r in panel)
            miss=sum(float(r["classic_wall_ns"]) for r in panel if r["verified_split"]=="0")
            first=sum(r["attempts_used"]=="1" for r in hits)
            w.writerow([seed,b,name,len(panel),len(hits),first,len(hits)-first,len(panel)-len(hits),
                        f"{cost/1000:.3f}",f"{miss/1000:.3f}",f"{cost/miss:.6f}" if miss else "inf"])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("manifest","local_orders","local_rational","primary_times","replication_times",
                 "candidate_output","policy_output","summary_output"):ap.add_argument(name,type=Path)
    o=ap.parse_args()
    with o.manifest.open() as f:
        labels={r["n_hex"]:(int(r["seed"]),int(r["id"]),int(r["bits"]),int(r["p_hex"],16),int(r["q_hex"],16))
                for r in csv.DictReader(f,delimiter="\t") if int(r["id"])<33 and int(r["seed"]) in (105211,105223)}
    orders=load_orders((o.local_orders,o.local_rational))
    times=clocks((o.primary_times,o.replication_times))
    with o.candidate_output.open("w") as c,o.policy_output.open("w") as p:run(orders,labels,times,c,p)
    with o.policy_output.open() as src,o.summary_output.open("w") as d:summarize(csv.DictReader(src,delimiter="\t"),d)
