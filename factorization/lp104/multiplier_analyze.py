"""Reconcile every selected multiplier and summarize the paired timing measurements."""
import argparse
import csv
from collections import defaultdict
from math import log, prod
from pathlib import Path
from random import Random
from statistics import mean, median

from multiplier_build import PRIMES, local_weights

CANDIDATES = ((1,17,33,41,57,65,73,89),(3,11,19,35,43,51,59,67),
              (5,13,21,29,37,53,61,69),(7,15,23,31,39,47,55,71))
NAMES = ("stock","moment-0","moment-1/4","moment-1/2",*(f"rank-{r}" for r in range(1,9)))


def predicted(n):
    cap = min(128, int(2**((100.9 if n.bit_length() <= 96 else 164.9) - log(n,2))))
    scores = []
    for k in CANDIDATES[(n%8)//2]:
        if k > cap:
            continue
        stock = log(k)
        moments = [-.5*log(k)]*3
        for p in PRIMES[1:]:
            symbol = pow((k*n)%p,(p-1)//2,p)
            if symbol:
                stock += (-1 if symbol == 1 else 1)*log(p)/p
            if symbol in (0,1):
                for j,t in enumerate((0,.25,.5)):
                    moments[j] += local_weights(p,t)[1-symbol]
        scores.append((stock,k,*moments))
    ordered = [r[1] for r in sorted(scores)]
    best = [max(scores,key=lambda r:r[t])[1] for t in (2,3,4)]
    return [0,*best,*ordered,*([ordered[0]]*(8-len(ordered)))]


def verify_formula():
    # Count all residue classes at every prime power through p^4.
    for p in (3,5,7,11):
        nonres = next(x for x in range(2,p) if pow(x,(p-1)//2,p) != 1)
        for d in (1,p,nonres):
            for e in range(1,5):
                expected = 2 if d == 1 else int(d == p and e == 1)
                if sum((x*x-d) % (p**e) == 0 for x in range(p**e)) != expected:
                    raise ValueError("incorrect local root count")
            if d == nonres:
                continue
            for t in (.25,.5):
                z = p**t
                # Finite survival identity plus the geometric tail for e > 4.
                moment = 1.
                for e in range(1,5):
                    moment += (z**e-z**(e-1))*sum((x*x-d)%(p**e)==0 for x in range(p**e))/p**e
                if d == 1:
                    moment += 2*(z-1)/p*(z/p)**4/(1-z/p)
                if abs(log(moment)/t-local_weights(p,t)[int(d == p)]) > 1e-12:
                    raise ValueError("incorrect local moment")


def read(path):
    with path.open() as f:
        return list(csv.DictReader((s for s in f if not s.startswith("#")),delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    parser.add_argument("timings",type=Path)
    args = parser.parse_args()
    verify_formula()
    ids = {}
    for r in read(args.manifest):
        n = int(r["n_hex"],16)
        key = (int(r["seed"]), int(r["id"]))
        if key in ids or n != prod(int(r[s],16) for s in ("p_hex","q_hex")) or n.bit_length() != int(r["bits"]):
            raise ValueError("invalid certified panel")
        ids[key] = n
    if len(ids) != 198 or len(set(ids.values())) != len(ids):
        raise ValueError("incorrect input count")
    choices = {key:predicted(n) for key,n in ids.items()}
    samples = {"wall":{}, "cpu":{}}
    fallback = {}
    for r in read(args.timings):
        key, method = (int(r["seed"]),int(r["id"])),int(r["method"])
        if (not 0 <= method < 12 or int(r["n_hex"],16) != ids[key] or
            int(r["bits"]) != ids[key].bit_length() or choices[key][method] != int(r["k"])):
            raise ValueError("selected native multiplier disagrees with independent score")
        if (key,method) in fallback:
            raise ValueError("duplicate measurement")
        fallback[key,method] = int(r["fallback"])
        for clock,d in samples.items():
            v = [int(x)/1000 for x in r[clock+"_ns"].split(",")]
            if len(v) != 6 or min(v) <= 0:
                raise ValueError("invalid timing")
            d[key,method] = v
    if len(fallback) != 198*12:
        raise ValueError("incomplete methods or inputs")
    print(f"Verified {len(ids)} products, {len(fallback)} policies on individual inputs, "
          f"{len(fallback)*6} measured calls with both clocks; {sum(fallback.values())} input-policy fallbacks.")
    seeds = sorted({s for s,i in ids})
    groups = [(str(seed),[k for k in ids if k[0]==seed]) for seed in seeds]
    groups += [("all",list(ids))]
    print("clock\tgroup\tstock_or_policy\tmean_us\tstock/policy")
    for clock,d in samples.items():
        m = {key:median(v) for key,v in d.items()}
        for name, keys in groups:
            stock = mean(m[k,0] for k in keys)
            for j,policy in enumerate(NAMES):
                v = mean(m[k,j] for k in keys)
                print(clock,name,policy,f"{v:.3f}",f"{stock/v:.4f}",sep="\t")
            v = mean(min(m[k,j] for j in range(4,12)) for k in keys)
            print(clock,name,"best-rank-in-hindsight",f"{v:.3f}",f"{stock/v:.4f}",sep="\t")
            held, base = [], []
            for k in keys:
                for train,test in ((0,1),(1,0)):
                    j = min(range(4,12),key=lambda j:median(d[k,j][train::2]))
                    held.append(median(d[k,j][test::2]))
                    base.append(median(d[k,0][test::2]))
            print(clock,name,"rank-selected-on-other-reps",f"{mean(held):.3f}",
                  f"{mean(base)/mean(held):.4f}",sep="\t")
        if clock=="wall":
            bins = defaultdict(list)
            for k,n in ids.items():
                bins[n.bit_length()].append(k)
            print("# Wall ratios stock / policy. Paired bootstrap, resample within each width, 2000 draws.")
            for ref,j in ((0,1),(0,2),(0,3),(4,1),(4,2),(1,2),(1,3)):
                rng = Random(709151)
                ratios = []
                for _ in range(2000):
                    draw = [k for cases in bins.values() for k in rng.choices(cases,k=len(cases))]
                    ratios.append(sum(m[k,ref] for k in draw)/sum(m[k,j] for k in draw))
                ratios.sort()
                ratio = sum(m[k,ref] for k in ids)/sum(m[k,j] for k in ids)
                ref_choice = 4 if ref == 0 else ref
                print("#",NAMES[ref],"/",NAMES[j],"changed",sum(choices[k][j]!=choices[k][ref_choice] for k in ids),
                      "ratio",f"{ratio:.4f}","interval",f"{ratios[49]:.4f}",f"{ratios[1949]:.4f}")


if __name__ == "__main__":
    main()
