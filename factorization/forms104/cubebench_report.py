"""Reconcile native signed coefficient-box results with complete service output."""
import argparse
from pathlib import Path
from statistics import mean, median

from bench_inputs import SEEDS
from bench_probe import records

BOUNDS=(0,32,128,512,128,512)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("inputs","timing","probe"):
        p.add_argument(name,type=Path)
    p.add_argument("--strong",type=Path,help="same-input single-form benchmark for overlap comparison")
    args=p.parse_args()
    cases={int(r["n_hex"],16):(int(r["seed"]),int(r["id"]),int(r["bits"]),int(r["p_hex"],16),int(r["q_hex"],16))
           for r in records(args.inputs)}
    if len(cases)!=192 or any(labels[3]*labels[4]!=n for n,labels in cases.items()):
        raise ValueError("incorrect certified manifest")

    def reconcile(row):
        n=int(row["n_hex"],16)
        seed,i,b,lo,hi=cases[n]
        d=int(row["divisor_hex"],16)
        if (seed,i,b)!=tuple(int(row[t]) for t in ("seed","id","bits")) or (d and d not in (lo,hi)):
            raise ValueError("factor or input labels disagree")
        return n,d

    probes={}
    for row in records(args.probe):
        n,d=reconcile(row)
        bound,k=int(row["B"]),int(row["k"])
        key=(n,bound,k)
        a=tuple(map(int,row["coefficients"].split(",")))
        if (key in probes or bound not in BOUNDS[1:4] or k not in (1,3,5,7) or int(row["radius"])!=8 or
            len(a)!=4 or any(abs(x)>8 for x in a) or bool(d)!=bool(any(a) or int(row["direct"]))):
            raise ValueError("invalid cube certificate")
        probes[key]=(d,*(int(row[c]) for c in ("squares","compositions","collisions","lifts")))
    if len(probes)!=12*len(cases):
        raise ValueError("incomplete cube probe")
    times={}
    hits={}
    for row in records(args.timing):
        n,d=reconcile(row)
        m=int(row["method"])
        if (n,m) in times or not 0<=m<6 or int(row["B"])!=BOUNDS[m]:
            raise ValueError("invalid service method or bound")
        seq=[] if m==0 else [1] if m<=3 else [1,3,5,7]
        expected=next(((k,probes[n,BOUNDS[m],k][0]) for k in seq if probes[n,BOUNDS[m],k][0]),(0,0))
        if (int(row["winning_k"]),d)!=expected:
            raise ValueError("service and independent cube probe disagree")
        sample=[list(map(int,row[c].split(","))) for c in ("wall_ns","cpu_ns")]
        if any(len(v)!=6 or min(v)<=0 for v in sample):
            raise ValueError("invalid service timings")
        times[n,m]=tuple(median(v)/1000 for v in sample)
        hits[n,m]=bool(d)
    if len(times)!=6*len(cases):
        raise ValueError("incomplete timings")
    print("# All timings below are means of per-input six-sample medians in microseconds.")
    print("cohort","B","k","cases","splits","wall_us","cpu_us","noop_us","noop/wall","free_hit_us","noop/free",sep="\t")
    groups=[]
    for cohort,seeds in ((1,SEEDS[:3]),(2,SEEDS[3:]),("both",SEEDS)):
        ns=[n for n,c in cases.items() if c[0] in seeds]
        groups.append((cohort,ns))
        direct=mean(times[n,0][0] for n in ns)
        for m in range(7):
            if m<6:
                used=[n for n in ns if hits[n,m]]
                wall,cpu=(mean(times[n,m][i] for n in ns) for i in range(2))
                cost=[f"{wall:.3f}",f"{cpu:.3f}",f"{direct:.3f}",f"{direct/wall:.4f}"]
                k=0 if not m else 1 if m<=3 else "1/3/5/7"
                B=BOUNDS[m]
            else:
                used=[n for n in ns if any(probes[n,b,k][0] for b in BOUNDS[1:4] for k in (1,3,5,7))]
                cost=["-","-",f"{direct:.3f}","-"]
                B,k="all","all"
            left=sum(times[n,0][0] for n in ns if n not in used)/len(ns)
            print(cohort,B,k,len(ns),len(used),*cost,f"{left:.3f}",
                  f"{direct/left:.4f}" if left else "unbounded",sep="\t")
    print("# Individual cell counts include every unit of required setup and hash collisions in the native search.")
    print("cohort","B","k","cells","split_cells","squares","compositions","collisions","lifts",sep="\t")
    for cohort,ns in groups:
        for b in BOUNDS[1:4]:
            for k in (1,3,5,7):
                cells=[probes[n,b,k] for n in ns]
                print(cohort,b,k,len(cells),sum(bool(c[0]) for c in cells),
                      *(sum(c[i] for c in cells) for i in range(1,5)),sep="\t")
    if args.strong:
        single={}
        for row in records(args.strong):
            n,d=reconcile(row)
            b,k,hi=(int(row[c]) for c in ("B1","k","B2"))
            if b==512 and k in (1,3,5,7) and hi in (0,65536):
                key=n,k,hi
                if key in single:
                    raise ValueError("duplicate single-form component")
                single[key]=d
        if len(single)!=8*len(cases):
            raise ValueError("incomplete same-input single-form data")
        print("# Comparison of B=512 over four k; free answers on the union, matched cube no-op on misses.")
        print("cohort","single_B2","cube_hits","single_hits","both_hits","cube_only","single_only","union",
              "free_union_us","noop/free_union",sep="\t")
        for cohort,ns in groups:
            cube={n for n in ns if hits[n,5]}
            for hi in (0,65536):
                first={n for n in ns if any(single[n,k,hi] for k in (1,3,5,7))}
                combined=cube|first
                free=sum(times[n,0][0] for n in ns if n not in combined)/len(ns)
                stock=mean(times[n,0][0] for n in ns)
                print(cohort,hi,len(cube),len(first),len(cube&first),len(cube-first),len(first-cube),
                      len(combined),f"{free:.3f}",f"{stock/free:.4f}",sep="\t")


if __name__=="__main__":
    main()
