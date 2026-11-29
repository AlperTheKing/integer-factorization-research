"""Reconcile multiplier ranks, native trajectories and residuals against exact integers."""
import argparse
import csv
from collections import Counter
from functools import cache
from hashlib import sha256
from math import log, log2
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE.parent/"lp104"))
from multiplier_analyze import CANDIDATES, PRIMES


@cache
def ranks(n):
    cap=min(128,int(2**((100.9 if n.bit_length() <= 96 else 164.9)-log2(n))))
    scored=[]
    for k in CANDIDATES[(n%8)//2]:
        if k > cap:
            continue
        score=-0.5*log(k)
        for p in PRIMES[1:]:
            symbol=pow(k*n,(p-1)//2,p)
            if symbol == 0: score += log(p)/p
            if symbol == 1: score += 2*log(p)/(p-1)
        scored.append((k,score))
    return [k for k,_ in sorted(scored,key=lambda t: -t[1])]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def primary_reference(path):
    ref={}
    with path.open() as stream:
        for line in stream:
            t=line[0]
            if t=="I":
                hx=line.split()[4]
                ref[hx]=[]
            elif t=="P": ref[hx].append([line,[]])
            elif t=="K": ref[hx][-1][1].append(line)
            elif t=="Z": require(line.split()[1]=="2", "legacy stream was not solved")
    return ref


def verify(path, rank, manifest, reference):
    stats=Counter()
    done=set()
    poly=0
    for line in path.open():
        t,*v=line.split()
        if t=="I":
            hx=v[3]
            require(hx in manifest and hx not in done, "input mismatch")
            n=int(hx,16)
            choices=ranks(n)
            chosen=choices[rank-1] if len(choices)>=rank else 0
            poly=0
            prior_edges=[]
        elif t=="P":
            if rank==1 and poly:
                require(prior_edges==reference[hx][poly-1][1],"rank 1 retained rows differ")
            prior_edges=[]
            poly+=1
            ln,disp,a,b,k,ev,pmax,*fb=map(int,v)
            require(k==chosen and k*n%8==1 and a>0 and poly<=128,"incorrect k or geometry")
            if rank==1:
                require(reference[hx][poly-1][0]==line,"rank 1 polynomial differs")
            stats["polys"]+=1
            stats["positions"]+=ln
        elif t=="D":
            ordinal,c,ordinary=map(int,v)
            require(ordinal==poly and a*c==b*b-k*n and pmax==max(fb[:ordinary]) and
                    len(fb)==len(set(fb)),"incorrect coefficient, ordinal or base")
        elif t=="S":
            idx=list(map(int,v))
            require(len(set(idx))==len(idx)==ev,"selected position count")
            residuals={}
            for i in idx:
                require(0<=i<ln,"selected index outside interval")
                x=i-disp
                value=(a*x+2*b)*x+c
                require(value and a*value==(a*x+b)**2-k*n,"signed norm mismatch")
                stats["negative_selected"]+=value<0
                co=abs(value)
                for p in fb:
                    while co%p==0: co//=p
                    if co==1: break
                residuals[i]=co
            stats["selected"]+=ev
            accepted=set()
        elif t=="K":
            i,r=map(int,v)
            require(i in residuals and i not in accepted and residuals[i]==r and
                    (r==1 or pmax<r<1048576),"native accepted norm mismatch")
            accepted.add(i)
            prior_edges.append(line)
            stats["retained"]+=1
        elif t=="Z":
            status=v[0]
            require(int(v[1])==poly and int(v[2])==chosen,"status geometry mismatch")
            if rank==1 and poly:
                require(prior_edges==reference[hx][poly-1][1],"rank 1 last rows differ")
            if status=="solved":
                require(sorted(v[3:],key=lambda x:int(x,16))==manifest[hx] and
                        (rank!=1 or poly==len(reference[hx])),"complete answer/horizon mismatch")
            elif status=="cap": require(poly==128,"invalid cap")
            elif status=="unavailable": require(poly==chosen==0,"invalid missing rank")
            else: require(status=="exhausted","native error in trace")
            stats[status]+=1
            done.add(hx)
        else:
            raise ValueError(t)
    require(done==set(manifest),"incomplete panel")
    return stats


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("traces","old_primary","old_replication","checks"):
        p.add_argument(key,type=Path)
    args=p.parse_args()
    keys="polys positions selected retained negative_selected solved cap exhausted unavailable".split()
    with args.checks.open("w") as dest:
        w=csv.writer(dest,delimiter="\t",lineterminator="\n")
        w.writerow(["seed","rank",*keys,"sha256"])
        for seed,old in ((105211,args.old_primary),(105223,args.old_replication)):
            prior=primary_reference(old)
            with (args.traces/f"{seed}.tsv").open() as f:
                manifest={r["n_hex"]:sorted([r["p_hex"],r["q_hex"]],key=lambda x:int(x,16))
                          for r in csv.DictReader(f,delimiter="\t")}
            for rank in range(1,5):
                path=args.traces/f"{seed}-r{rank}.txt"
                stats=verify(path,rank,manifest,prior)
                w.writerow([seed,rank,*(stats[k] for k in keys),sha256(path.read_bytes()).hexdigest()])
