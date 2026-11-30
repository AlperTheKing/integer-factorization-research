"""Upper bounds for fixed-curve ECM when each new x is uniform in its chosen twist."""
import argparse
import csv
from collections import defaultdict
from decimal import Context, Decimal, ROUND_CEILING, ROUND_FLOOR
from fractions import Fraction
from functools import cache
from math import gcd, isqrt, lcm
from pathlib import Path


@cache
def divisors(n):
    return tuple(sorted({v for d in range(1,isqrt(n)+1) if n%d == 0 for v in (d,n//d)}))


def allowed_orders():
    # Q=(0,0) implies 30Q=O; 30Q=(0,0) implies 60Q=O.
    # Both are already included among the actual infinity checks.
    babies = (1,7,11,13)
    giants = range(60,1531,30)
    exponents = {1,30,*babies,*giants}
    exponents.update(k+s*j for k in giants for j in babies for s in (-1,1))
    return sorted({d for exponent in exponents for d in divisors(exponent)})


def local_mass(small, large, m, orders):
    """Return successful/sampled point counts with the rational two-torsion removed."""
    if large%small:
        raise ValueError("invalid invariant factors")
    k1,k2 = gcd(small,m),gcd(large,m)
    h1,h2 = small//k1,large//k2
    exact = {}
    for t in orders:
        if h2%t:
            continue
        total = gcd(h1,t)*gcd(h2,t)
        exact[t] = total - sum(exact[d] for d in divisors(t) if d!=t)
    special = gcd(small,2)*gcd(large,2)
    hits = k1*k2*sum(exact.values()) - special
    space = small*large - special
    if not 0 <= hits <= space:
        raise ArithmeticError("invalid order counts")
    return hits,space


def verify():
    # Enumerate points as pairs in their invariant-factor decomposition. Use
    # a small exponent and endpoint set so both hits and misses occur.
    orders = (1,2,3,4,5,6,8,9,10,12)
    checks = 0
    for small in range(1,9):
        for large in range(small,97,small):
            for m in (2,6,12):
                hit = space = 0
                for x in range(small):
                    for y in range(large):
                        t = lcm(small//gcd(x,small),large//gcd(y,large))
                        if t <= 2:
                            continue
                        space += 1
                        hit += t//gcd(t,m) in orders
                if local_mass(small,large,m,orders) != (hit,space):
                    raise ArithmeticError((small,large,m))
                checks += 1
    return checks


def missed_fraction(groups, bound):
    m = lcm(*range(1,bound+1))
    orders = allowed_orders()
    output = {}
    for p,twists in groups.items():
        mass = [local_mass(*twists[s],m,orders) for s in (1,-1)]
        if sum(a*b for a,b in twists.values()) != 2*(p+1):
            raise ArithmeticError("twist order sum")
        if any(total<=0 or total%2 or hits%2 for hits,total in mass):
            raise ArithmeticError("invalid number of x-coordinates")
        uniform = Fraction(sum(hits for hits,total in mass),sum(total for hits,total in mass))
        favorable = max(Fraction(hits,total) for hits,total in mass)
        output[p] = (1-uniform,1-favorable)
    return output


def controls(paths):
    prices = {}
    for path in paths:
        with path.open() as src:
            for row in csv.DictReader(src,delimiter="\t"):
                if (row["method"],row["policy"]) != ("classical","first-polynomial"):
                    continue
                samples = sorted(map(int,row["wall_ns"].split(",")))
                if len(samples)!=6 or row["n_hex"] in prices:
                    raise ValueError("missing or ambiguous classical price")
                prices[row["n_hex"]] = samples[2]+samples[3]  # twice median in ns
    return prices


def weighted_bound(misses, costs, count, rounding):
    ctx = Context(prec=48,rounding=rounding)
    result = Decimal(0)
    for miss,cost in zip(misses,costs,strict=True):
        power = ctx.divide(Decimal(miss.numerator),Decimal(miss.denominator))
        value = Decimal(cost)
        exponent = count
        while exponent:
            if exponent & 1:
                value = ctx.multiply(value,power)
            exponent >>= 1
            if exponent:
                power = ctx.multiply(power,power)
        result = ctx.add(result,value)
    return result


def threshold(misses,costs,target):
    budget = Fraction(sum(costs),target)
    if sum(c for c,p in zip(costs,misses,strict=True) if p==1) >= budget:
        return None
    def possible(count):
        lower = Fraction(weighted_bound(misses,costs,count,ROUND_FLOOR))
        upper = Fraction(weighted_bound(misses,costs,count,ROUND_CEILING))
        if upper <= budget:
            return True
        if lower > budget:
            return False
        raise ArithmeticError("precision insufficient to certify threshold")
    lo,hi = 0,1
    while not possible(hi):
        lo,hi = hi,2*hi
    while hi-lo>1:
        mid = (lo+hi)//2
        if possible(mid): hi = mid
        else: lo = mid
    return hi


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("groups",type=Path)
    ap.add_argument("inputs",type=Path)
    ap.add_argument("baselines",type=Path,nargs="+")
    ap.add_argument("--additional-groups",type=Path)
    ap.add_argument("--events",type=Path)
    ap.add_argument("--bounds",nargs="+",type=int,default=[64,128])
    args = ap.parse_args()
    if verify() == 0:
        raise ArithmeticError("missing enumeration")
    curves = defaultdict(lambda:defaultdict(dict))
    for path in (args.groups,args.additional_groups):
        if path is None: continue
        with path.open() as src:
            for r in csv.DictReader(src,delimiter="\t"):
                p,a,s = int(r["prime"]),r["A"],int(r["legendre"])
                if s not in (-1,1) or s in curves[a][p]:
                    raise ValueError("ambiguous group")
                curves[a][p][s] = int(r["n1"]),int(r["n2"])
    if args.events:
        orders = set(allowed_orders())
        with args.events.open() as src:
            for r in csv.DictReader(src,delimiter="\t"):
                for suffix in ("p","q"):
                    if (int(r["residual_"+suffix]) in orders) != bool(int(r["local_hit_"+suffix])):
                        raise ArithmeticError(("unexpected local event",r["n_hex"],r["A"],r["x"]))
    prices = controls(args.baselines)
    with args.inputs.open() as src:
        panel = {r["n_hex"]:tuple(int(r[k],16) for k in ("p_hex","q_hex"))
                 for r in csv.DictReader(src,delimiter="\t") if r["n_hex"] in prices}
    if len(panel)!=66 or panel.keys()!=prices.keys() or any(p*q!=int(h,16) for h,(p,q) in panel.items()):
        raise ValueError("incorrect input or timing panel")
    print("A\tB1\tstart_policy\tinputs\tmean_local_union_upper\tfree_speed_1_upper\tfree_speed_4_upper\tminimum_trials_10x\tminimum_trials_20x")
    selections = [(a,[a]) for a in curves] + [("best-of-both",["5","9"])]
    if args.additional_groups:
        added = [a for a in curves if a not in ("5","9")]
        if not added:
            raise ValueError("no additional curves")
        selections += [("best-of-Suyama",added),("best-of-all",list(curves))]
    for bound in args.bounds:
        if bound < 2:
            raise ValueError("bound must include doubling")
        rates = {a:missed_fraction(groups,bound) for a,groups in curves.items()}
        for a,choices in selections:
            for col,policy in enumerate(("uniform-x","best-local-twist")):
                misses = [min(rates[c][p][col]*rates[c][q][col] for c in choices) for p,q in panel.values()]
                costs = [prices[h] for h in panel]
                ratios = [Fraction(sum(costs),1)/sum(w*p**k for p,w in zip(misses,costs,strict=True)) for k in (1,4)]
                mean = 1-sum(misses)/len(misses)
                print(a,bound,policy,len(panel),float(mean),*(float(r) for r in ratios),
                      *(threshold(misses,costs,t) for t in (10,20)),sep="\t",flush=True)


if __name__ == "__main__":
    main()
