"""Validate and summarize complete factorization for two real-quadratic order choices."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

from bench_report import COUNTERS, records, ratio_interval


METHODS=("matched-MPQS","FLINT","PARI","stock-MPQS","width-ECM-MPQS",
         "k1-ordinary","k1-CF","k1-order-CF","scored-ordinary","scored-CF",
         "scored-order-CF","scored-order-ordinary")
SEEDS=(104801,104803,104851,104857)
PAIRS=((5,8),(6,9),(6,7),(9,10),(8,11),(10,11))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs",type=Path)
    parser.add_argument("timing",type=Path)
    parser.add_argument("--previous",type=Path,help="check both k=1 reference paths against the earlier norm panel")
    args=parser.parse_args()
    labels={}
    for row in records(args.inputs):
        n,p,q=(int(row[k],16) for k in ("n_hex","p_hex","q_hex"))
        seed,i,bits=(int(row[k]) for k in ("seed","id","bits"))
        if n in labels or p*q!=n or p>=q or n.bit_length()!=bits or bits!=72+i%33 or not 0<=i<66:
            raise ValueError("invalid input factors or stratification")
        labels[n]=(seed,i,bits,p,q)
    if Counter(r[0] for r in labels.values())!={s:66 for s in SEEDS} or len(set(r[:2] for r in labels.values()))!=264:
        raise ValueError("invalid seed panels")
    obs={}
    hits=defaultdict(set)
    for row in records(args.timing):
        n,d=(int(row[k],16) for k in ("n_hex","divisor_hex"))
        seed,i,bits,p,q=labels[n]
        m=int(row["method"])
        config=tuple(int(row[k]) for k in ("bound","limit","mode"))
        if ((n,m) in obs or m not in range(12) or d not in (0,p,q) or
            (seed,i,bits)!=tuple(int(row[k]) for k in ("seed","id","bits")) or
            config!=((256,64,m-5) if m>=5 else (0,0,0))):
            raise ValueError("invalid timing row")
        samples=[list(map(int,row[k].split(","))) for k in ("wall_ns","cpu_ns")]
        if any(len(s)!=6 or min(s)<=0 for s in samples):
            raise ValueError("invalid timing observations")
        counters=tuple(int(row[k]) for k in COUNTERS)
        polynomials,last_prime=int(row["k0"]),int(row["k1"])
        if min(counters)<0 or not 0<=polynomials<=64 or counters[0]!=513*polynomials:
            raise ValueError("invalid polynomial count")
        if m>=5 and (not d and polynomials!=64 or polynomials and last_prime<73):
            raise ValueError("incomplete search")
        obs[n,m]=(*(median(s)/1000 for s in samples),counters,d,polynomials,last_prime)
        if d: hits[m].add(n)
    if len(obs)!=264*12:
        raise ValueError("incomplete timed panel")
    for n in labels:
        if n%4!=1 and obs[n,6][2:]!=obs[n,7][2:]:
            raise ValueError("inapplicable half-order branch differs from the integer control")
    if args.previous:
        checked=set()
        for row in records(args.previous):
            k=int(row["method"])
            if k not in (10,11):
                continue
            n=int(row["n_hex"],16)
            wanted=(tuple(int(row[t]) for t in COUNTERS),int(row["divisor_hex"],16),int(row["k0"]),int(row["k1"]))
            key=(n,k-5)
            if key in checked or labels[n][0] not in SEEDS[:2] or obs[key][2:]!=wanted:
                raise ValueError("earlier k=1 norm-panel reference differs")
            checked.add(key)
        if len(checked)!=264:
            raise ValueError("missing earlier k=1 reference observations")

    groups=[("development",SEEDS[:2]),("replication",SEEDS[2:]),("all",SEEDS)]
    groups.extend((str(s),(s,)) for s in SEEDS)
    groups=[(name,[n for n,r in labels.items() if r[0] in seeds]) for name,seeds in groups]
    groups.extend((f"bits-{a}-{b}",[n for n,r in labels.items() if a<=r[2]<=b])
                  for a,b in ((72,79),(80,87),(88,95),(96,104)))
    groups.extend((f"mod4-{a}",[n for n in labels if n%4==a]) for a in (1,3))
    print("# Elapsed and CPU microseconds are means of six-observation per-input medians.")
    print("group","method","inputs","splits","wall_us","cpu_us","control_us","control/actual","lo95","hi95",
          "positions","full","partials","paired","dependencies","duplicates","capacity_drops",sep="\t")
    for group,ns in groups:
        ctrl=[obs[n,0][0] for n in ns]
        for m,name in enumerate(METHODS):
            wall=[obs[n,m][0] for n in ns]
            lo,hi=ratio_interval(ctrl,wall)
            total=tuple(sum(obs[n,m][2][j] for n in ns) for j in range(7))
            print(group,name,len(ns),len(hits[m].intersection(ns)),f"{mean(wall):.3f}",
                  f"{mean(obs[n,m][1] for n in ns):.3f}",f"{mean(ctrl):.3f}",f"{mean(ctrl)/mean(wall):.4f}",
                  f"{lo:.4f}",f"{hi:.4f}",*total,sep="\t")
        union=set.union(*[hits[m].intersection(ns) for m in range(5,12)])
        free=sum(x for n,x in zip(ns,ctrl) if n not in union)/len(ns)
        print("#",group,"union",len(union),"free_hit_us",f"{free:.3f}","control/free",
              f"{mean(ctrl)/free:.4f}" if free else "unbounded")
        for a,b in PAIRS:
            h1,h2=hits[a].intersection(ns),hits[b].intersection(ns)
            wt1,wt2=([obs[n,m][0] for n in ns] for m in (a,b))
            lo,hi=ratio_interval(wt1,wt2)
            print("#",group,METHODS[a],METHODS[b],"onlyA",len(h1-h2),"common",len(h1&h2),
                  "onlyB",len(h2-h1),"A/B",f"{mean(wt1)/mean(wt2):.4f}",f"[{lo:.4f},{hi:.4f}]")


if __name__=="__main__":
    main()
