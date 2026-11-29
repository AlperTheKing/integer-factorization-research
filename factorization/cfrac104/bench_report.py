"""Verify the two balanced panels and summarize paired complete-service measurements."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
import random
from statistics import mean, median


POLICIES = (
    ("matched-MPQS",0,0,0), ("FLINT",0,0,0), ("PARI",0,0,0),
    ("stock-MPQS",0,0,0), ("width-ECM-MPQS",0,0,0),
    ("single127-256",127,256,0), ("single127-2048",127,2048,0),
    ("isolated127-2048",127,2048,1), ("shared127-2048",127,2048,2),
    ("single251-8192",251,8192,0), ("isolated251-8192",251,8192,1),
    ("shared251-8192",251,8192,2),
)
COUNTERS = ("steps","smooth","partials","paired","dependencies","cross_pairs","cross_dependencies")


def records(path):
    with path.open() as f:
        yield from csv.DictReader((line for line in f if not line.startswith("#")), delimiter="\t")


def ratio_interval(numer, denom):
    rng = random.Random(104815)
    ratios = []
    for _ in range(999):
        indices = rng.choices(range(len(numer)), k=len(numer))
        ratios.append(sum(numer[i] for i in indices)/sum(denom[i] for i in indices))
    ratios.sort()
    return ratios[24],ratios[974]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest",type=Path)
    ap.add_argument("bench",type=Path)
    args = ap.parse_args()
    cases = {}
    for r in records(args.manifest):
        seed, i, b = (int(r[k]) for k in ("seed","id","bits"))
        n, p, q = (int(r[k],16) for k in ("n_hex","p_hex","q_hex"))
        if p*q!=n or p>=q or n.bit_length()!=b or n in cases or i not in range(66) or b!=72+i%33:
            raise ValueError("bad factor labels")
        cases[n]=(seed,i,b,p,q)
    if Counter(x[0] for x in cases.values())!={104801:66,104803:66} or len(set(x[:2] for x in cases.values()))!=132:
        raise ValueError("unexpected panel composition")
    observations = {}
    hits = defaultdict(set)
    for r in records(args.bench):
        n, d = int(r["n_hex"],16), int(r["divisor_hex"],16)
        seed,i,b,p,q = cases[n]
        m = int(r["method"])
        if ((n,m) in observations or not 0<=m<len(POLICIES) or
            tuple(int(r[x]) for x in ("seed","id","bits"))!=(seed,i,b) or
            tuple(int(r[x]) for x in ("bound","limit","mode"))!=POLICIES[m][1:] or d not in (0,p,q)):
            raise ValueError("invalid stage row")
        wall,cpu = (list(map(int,r[tag].split(","))) for tag in ("wall_ns","cpu_ns"))
        if len(cpu)!=6 or len(wall)!=6 or min(wall+cpu)<=0:
            raise ValueError("invalid observations")
        counters = tuple(int(r[tag]) for tag in COUNTERS)
        steps,smooth,partials,paired,deps,cross_pairs,cross_deps = counters
        if min(counters)<0 or steps>POLICIES[m][2] or cross_pairs>paired or cross_deps>deps:
            raise ValueError("invalid native counters")
        if not POLICIES[m][1] and (d or any(counters)):
            raise ValueError("control unexpectedly entered continued fractions")
        observations[n,m]=(median(wall)/1000,median(cpu)/1000,counters)
        if d:
            hits[m].add(n)
    if len(observations)!=len(cases)*len(POLICIES):
        raise ValueError("missing rows")
    groups=[("first",[n for n,r in cases.items() if r[0]==104801]),
            ("second",[n for n,r in cases.items() if r[0]==104803]),("all",list(cases))]
    groups.extend((f"{a}-{b}",[n for n,r in cases.items() if a<=r[2]<=b])
                  for a,b in ((72,79),(80,87),(88,95),(96,104)))
    print("# All times in microseconds, equal weight per input after taking six-sample medians.")
    print("group","policy","inputs","front_splits","wall_us","cpu_us","control_us","control/actual",
          "lo95","hi95","free_hit_us","control/free",*COUNTERS,sep="\t")
    for group,ns in groups:
        base=[observations[n,0][0] for n in ns]
        direct=mean(base)
        for m,(label,*_) in enumerate(POLICIES):
            wall=[observations[n,m][0] for n in ns]
            cpu=mean(observations[n,m][1] for n in ns)
            free=sum(t for n,t in zip(ns,base) if n not in hits[m])/len(ns)
            lo,hi=ratio_interval(base,wall)
            counts=[sum(observations[n,m][2][i] for n in ns) for i in range(len(COUNTERS))]
            print(group,label,len(ns),len(hits[m].intersection(ns)),f"{mean(wall):.3f}",f"{cpu:.3f}",
                  f"{direct:.3f}",f"{direct/mean(wall):.4f}",f"{lo:.4f}",f"{hi:.4f}",f"{free:.3f}",
                  f"{direct/free:.4f}" if free else "unbounded",*counts,sep="\t")
        union=set.union(*[hits[m].intersection(ns) for m in range(5,len(POLICIES))])
        free=sum(t for n,t in zip(ns,base) if n not in union)/len(ns)
        print("#",group,"union",len(union),"free_hit_us",f"{free:.3f}","control/free",
              f"{direct/free:.4f}" if free else "unbounded")
        for isolated,shared in ((7,8),(10,11)):
            print("#",group,"B",POLICIES[shared][1],"shared_only",len((hits[shared]-hits[isolated]).intersection(ns)),
                  "isolated_only",len((hits[isolated]-hits[shared]).intersection(ns)))


if __name__ == "__main__":
    main()
