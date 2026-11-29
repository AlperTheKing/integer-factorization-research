"""Prepare cost-study inputs and independently check complete quotients against exact division."""
import argparse
from math import isqrt
from pathlib import Path
from statistics import mean, median

from bench_report import records

BUDGETS=(64,256,1024,4096,16384)


def replay(n,k):
    d=n*k
    root=isqrt(d)
    out={}
    for half in (0,1):
        m,q=half,1+half
        total=0
        for j in range(1,BUDGETS[-1]+1):
            a=(root+m)//q
            m=a*q-m
            nom=d-m*m
            q,rem=divmod(nom,q)
            if rem or not 0<=m<=root or not 0<q<=2*root+1 or q%(1+half):
                raise ValueError("nonintegral or invalid complete-quotient denominator")
            total=(total+q)&((1<<64)-1)
            if j in BUDGETS: out[2+5*half+BUDGETS.index(j)]=(m,q,total)
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    parser.add_argument("work",type=Path)
    parser.add_argument("--timings",type=Path)
    args=parser.parse_args()
    rows={int(r["n_hex"],16):r for r in records(args.manifest)}
    ks={t:{int(r["n_hex"],16):int(r["k"]) for r in records(args.work) if r["method"]==t}
        for t in ("stock","moment-0")}
    if len(rows)!=198 or any(rows.keys()!=s.keys() for s in ks.values()):
        raise ValueError("bad corpus")
    if not args.timings:
        print("seed","id","bits","n_hex","p_hex","q_hex","k","kclass",sep="\t")
        for n,r in rows.items():
            print(*(r[x] for x in ("seed","id","bits","n_hex","p_hex","q_hex")),ks["stock"][n],ks["moment-0"][n],sep="\t")
        return
    values={}
    for r in records(args.timings):
        n,m=int(r["n_hex"],16),int(r["method"])
        src=rows[n]
        if (any(r[x]!=src[x] for x in ("seed","id","bits","n_hex")) or
            int(r["k"])!=ks["stock"][n] or int(r["chosen_k"])!=ks["moment-0" if m==1 else "stock"][n] or
            m not in range(12) or int(r["fallback"]) or int(r["steps"])!=(BUDGETS[(m-2)%5] if m>=2 else 0) or (n,m) in values):
            raise ValueError("mismatched input, policy or fallback")
        times=[list(map(int,r[k].split(","))) for k in ("wall_ns","cpu_ns")]
        if any(len(ts)!=6 or min(ts)<=0 for ts in times): raise ValueError("invalid timing")
        values[n,m]=(*(median(ts)/1000 for ts in times),tuple(int(r[k]) for k in ("P","Q","sumQ")))
    if len(values)!=len(rows)*12: raise ValueError("missing results")
    for n in rows:
        expected={0:(0,0,0),1:(0,0,0),**replay(n,ks["stock"][n])}
        for m,v in expected.items():
            if values[n,m][2]!=v: raise ValueError(f"independent recurrence mismatch {n:x}, {m}")
    print("# Microseconds per input; budget is one tenth of the faster full-reference mean in each group.")
    print("group","method","steps","n","wall_us","cpu_us","stock_us","classical_us","target_us","pct_of_target",sep="\t")
    for sel in ("all","104471","104477","104479","72-79","80-87","88-95","96-104"):
        members=[n for n,r in rows.items() if sel=="all" or r["seed"]==sel or
                 "-" in sel and int(sel.split("-")[0])<=int(r["bits"])<=int(sel.split("-")[1])]
        ref=[mean(values[n,m][0] for n in members) for m in (0,1)]
        target=min(ref)/10
        for m in range(12):
            name=("stock","classical")[m] if m<2 else ("integer" if m<7 else "half")
            steps=0 if m<2 else BUDGETS[(m-2)%5]
            wall,cpu=(mean(values[n,m][j] for n in members) for j in (0,1))
            print(sel,name,steps,len(members),*(f"{v:.3f}" for v in (wall,cpu,*ref,target)),
                  f"{100*wall/target:.2f}" if m>=2 else "NA",sep="\t")


if __name__=="__main__":
    main()
