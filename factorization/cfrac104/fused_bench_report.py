"""Reconcile complete native outputs, stopping work and paired wall/CPU timings."""
import argparse
from pathlib import Path
from statistics import mean,median
import sys

from bench_report import records,ratio_interval

METHODS=("stock","classical","disabled","online","half256","half1024","half4096","half16384")
CAPS=(0,0,0,0,256,1024,4096,16384)
OLD=(104471,104477,104479)
NEW=(104851,104857)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ("primary","secondary"): ap.add_argument(key,type=Path)
    ap.add_argument("--timing",type=Path)
    a=ap.parse_args()
    fields=("seed","id","bits","n_hex","p_hex","q_hex")
    labels={}
    for path,seeds in ((a.primary,OLD),(a.secondary,NEW)):
        for r in records(path):
            seed=int(r["seed"])
            if seed not in seeds: continue
            n,p,q=(int(r[k],16) for k in fields[-3:])
            if p*q!=n or p>=q or n.bit_length()!=int(r["bits"]) or n in labels:
                raise ValueError("invalid manifest product")
            labels[n]=r
    if len(labels)!=330 or {s:sum(int(r["seed"])==s for r in labels.values()) for s in OLD+NEW}!=dict.fromkeys(OLD+NEW,66):
        raise ValueError("missing input panel")
    if not a.timing:
        print(*fields,sep="\t")
        for r in labels.values(): print(*(r[f] for f in fields),sep="\t")
        return
    data={}
    for r in records(a.timing):
        n,m=int(r["n_hex"],16),int(r["method"])
        z=labels[n]
        if not (m in range(8) and (n,m) not in data and all(z[f]==r[f] for f in fields[:4]) and int(r["cap"])==CAPS[m]):
            raise ValueError("invalid row or policy")
        d=int(r["divisor_hex"],16)
        if d not in (0,int(z["p_hex"],16),int(z["q_hex"],16)) or bool(d)!=(r["source"] in ("cf","sieve")):
            raise ValueError("bad split")
        attempts=int(r["attempts"]); poly=int(r["stop_poly"]); seed_steps=int(r["cf_steps"])
        if seed_steps>attempts*CAPS[m] or (m>=2 and not attempts) or (r["source"]=="cf" and poly and attempts==1):
            raise ValueError("bad termination counters")
        seq=[list(map(int,r[k].split(","))) for k in ("wall_ns","cpu_ns")]
        if any(len(s)!=6 or min(s)<=0 for s in seq): raise ValueError("bad timing")
        data[n,m]=(median(seq[0])/1000,median(seq[1])/1000,r)
    if len(data)!=330*8: raise ValueError("incomplete timings")
    for n in labels:
        stock=data[n,2][2]
        for m in range(3,8):
            r=data[n,m][2]
            if int(r["attempts"])==1 and (r["k"]!=stock["k"] or int(r["stop_poly"])>int(stock["stop_poly"])):
                raise ValueError("active route differs from the matched native schedule")
    groups=[("primary",OLD),("replication",NEW),("all",OLD+NEW),*((str(s),(s,)) for s in OLD+NEW)]
    groups=[(g,[n for n,r in labels.items() if int(r["seed"]) in ss]) for g,ss in groups]
    groups.extend((f"{lo}-{hi}",[n for n in labels if lo<=n.bit_length()<=hi]) for lo,hi in ((72,79),(80,87),(88,95),(96,104)))
    print("group","method","inputs","cf_stops","online_stops","native_stops","fallbacks","wall_us","cpu_us",
          "stock/actual","classical/actual","disabled/actual","paired_lo95","paired_hi95","polynomials","cf_steps",
          "cf_rows","sieve_rows","peak_workspace_bytes",sep="\t")
    for g,ns in groups:
        baselines=[mean(data[n,j][0] for n in ns) for j in range(3)]
        for m,name in enumerate(METHODS):
            t=[data[n,m][0] for n in ns]
            rows=[data[n,m][2] for n in ns]
            lo,hi=ratio_interval([data[n,2][0] for n in ns],t)
            stops=[sum(r["source"]==s for r in rows) for s in ("cf","sieve","native")]
            print(g,name,len(ns),*stops,sum(int(r["fallback"]) for r in rows),f"{mean(t):.3f}",
                  f"{mean(data[n,m][1] for n in ns):.3f}",*(f"{b/mean(t):.4f}" for b in baselines),
                  f"{lo:.4f}",f"{hi:.4f}",*(sum(int(r[k]) for r in rows) for k in ("stop_poly","cf_steps","cf_rows","sieve_rows")),
                  max(int(r["workspace_bytes"]) for r in rows),sep="\t")


if __name__=="__main__": main()
