"""Check all native lift witnesses and summarize the exact gain in reach of the cube."""
import argparse
import subprocess
from collections import defaultdict
from math import gcd
from pathlib import Path
from statistics import median

from order_audit import read, HERE
from order_summary import exponent, success


def out(path):
    return { (int(r["n_hex"],16),int(r["k"]),int(r["B"])):r for r in read(path) }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("orders","oracle","probe","strong","bench","seed_tool"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--gp",default="gp")
    args=parser.parse_args()
    oracle,native=out(args.oracle),out(args.probe)
    orders={(int(r["n_hex"],16),int(r["k"])):r for r in read(args.orders)}
    if len(oracle)!=2304 or set(oracle)!=set(native) or len(orders)!=768:
        raise ValueError("incomplete cube experiment")
    classes=defaultdict(set)
    counts=defaultdict(int)
    positives=[]
    for (n,k,b),r in oracle.items():
        t=native[n,k,b]
        c=int(r["torsion_pairs"])
        u=int(r["productive_pairs"])
        d=int(t["divisor_hex"],16)
        coef=list(map(int,t["coefficients"].split(",")))
        if (not 0<=u<=c<=41760 or r["width"]!="8" or t["radius"]!="8" or
            len(coef)!=4 or max(map(abs,coef))>8 or bool(u)!=bool(d) or bool(any(coef))!=bool(d)
            or int(t["collisions"])>c or not d and int(t["collisions"])!=c):
            raise ValueError("inconsistent collision counts")
        counts[b,"total"]+=c
        counts[b,"productive"]+=u
        if d:
            if not 1<d<n or n%d:
                raise ValueError("invalid native factor")
            classes[b,"cube"].add(n)
            positives.append((n,k,b,d,coef))
        if any(success(orders[n,k],j,b) for j in range(4)):
            classes[b,"individual"].add(n)
    for r in read(args.strong):
        if int(r["B1"])==512 and int(r["B2"])==65536 and int(r["k"]) in (1,3,5,7) and int(r["divisor_hex"],16):
            classes[512,"strong"].add(int(r["n_hex"],16))
    times={int(r["n_hex"],16): median(map(int,r["wall_ns"].split(",")))/1000
           for r in read(args.bench) if r["method"]=="0"}
    if len(times)!=192 or set(times)!={n for n,k in orders}:
        raise ValueError("missing full-service baseline")
    keys=sorted({(n,k) for n,k,*_ in positives})
    inp="".join(f"{n:x} {k}\n" for n,k in keys)
    run=subprocess.run([str(args.seed_tool.resolve())],input=inp,text=True,capture_output=True,check=True)
    seeds={}
    for s in run.stdout.splitlines():
        ns,ks,*forms=s.split()
        n,k=int(ns,16),int(ks)
        p=list(map(int,forms[::2]));signs=list(map(int,forms[1::2]))
        r=orders[n,k]
        if [int(r[f"prime{j}"]) for j in range(4)]!=p or (n,k) in seeds:
            raise ValueError("prime form mismatch")
        D=-k*n if k*n%4==3 else -4*k*n
        triples=[]
        for l,b in zip(p,signs,strict=True):
            if (b*b-D)%(4*l) or not -l<=b<=l:
                raise ValueError("invalid reduced seed")
            triples.append(f"Qfb({l},{b},{(b*b-D)//(4*l)})")
        seeds[n,k]=triples
    if set(seeds)!=set(keys):
        raise ValueError("missing native seed signs")
    commands=[]
    for n,k,b,d,coef in positives:
        h=int(orders[n,k]["candidate_multiple"])
        word=",".join(f"qfbpow({f},{e})" for f,e in zip(seeds[n,k],coef,strict=True))
        commands.append(f"rr=[{word}];g=rr[1];for(j=2,4,g=qfbcomp(g,rr[j]));"
                        f"o=fsord(g,{h},factor({h}),qfbpow(g,0));"
                        f"print(o,\" \",fsdiv({n},qfbpow(g,o/2)))")
    run=subprocess.run([args.gp,"-qf",str(HERE/"order.gp")],input="\n".join(commands)+"\n",
                       text=True,capture_output=True,check=True)
    if run.stderr or len(run.stdout.splitlines())!=len(positives):
        raise ValueError("PARI witness replay failed: "+run.stderr[:500])
    print("# Reconstructed every successful native coefficient vector using the same prime forms in PARI.")
    print("n_hex","k","B","coefficients","word_order","order_after_odd_lcm","factor_hex",sep="\t")
    for (n,k,b,d,coef),line in zip(positives,run.stdout.splitlines(),strict=True):
        o,actual=map(int,line.split())
        rem=o//gcd(o,exponent(b))
        if actual!=d or rem<2 or rem & (rem-1):
            raise ValueError("invalid word-order certificate")
        print(f"{n:x}",k,b,",".join(map(str,coef)),o,rem,f"{d:x}",sep="\t")
    print("# B, torsion words up to sign, productive words, individual hits (4 x 4), cube hits, cube-only inputs")
    for b in (32,128,512):
        cube=classes[b,"cube"]; singles=classes[b,"individual"]
        if singles-cube:
            raise ValueError("coordinate axis disappeared from cube")
        print("#",b,counts[b,"total"],counts[b,"productive"],len(singles),len(cube),len(cube-singles))
    cube=classes[512,"cube"]; strong=classes[512,"strong"]
    union=cube|strong
    left=sum(v for n,v in times.items() if n not in union)
    print("# Cube / strong cyclic / common / union:",len(cube),len(strong),len(cube&strong),len(union))
    print("# Free complete solutions on the union; no-op MPQS on misses. Mean µs baseline/model and ratio:",
          f"{sum(times.values())/len(times):.3f}",f"{left/len(times):.3f}",f"{sum(times.values())/left:.4f}")


if __name__=="__main__":
    main()
