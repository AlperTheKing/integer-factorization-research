"""Exact offline CRT signatures for fixed rational torus points on published training inputs."""
import csv
import gzip
import itertools
import math
from fractions import Fraction
from functools import cache
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
REF = HERE.parent
FIELDS = (-1, -2, -3, 5)
M = math.lcm(*range(1, 97))
WIDTH = 12
CADO = {"p1", "pplus27", "pplus65", "ecm12a", "ecm12b", "ecm16", "ecmsigma"}


def support(n):
    primes = set()
    d = 2
    while d*d <= n:
        while n % d == 0:
            primes.add(d)
            n //= d
        d += 1
    if n > 1:
        primes.add(n)
    return primes


def bases(field):
    used = support(abs(2*field))
    selected = []
    for a in itertools.count(2, 2):
        primes = support(abs(a*a-field))
        if primes - used:
            used |= primes
            selected.append(a)
            if len(selected) == 8:
                return selected


def exponentiate(point, exponent, field, mod):
    x, y = point
    u, v = 1, 0
    while exponent:
        if exponent & 1:
            u, v = (u*x+field*v*y) % mod, (u*y+v*x) % mod
        x, y = (x*x+field*y*y) % mod, (2*x*y) % mod
        exponent >>= 1
    return u, v


def traces(mod, field, a, exponent):
    inverse = pow(a*a-field, -1, mod)
    point = ((a*a+field)*inverse % mod, 2*a*inverse % mod)
    x, y = exponentiate(point, exponent, field, mod)
    assert (x*x-field*y*y) % mod == 1
    trace = 2*x % mod
    prev, term = 2, trace
    terms = []
    for j in range(WIDTH):
        terms.append(term)
        prev, term = term, (trace*term-prev) % mod
    return terms


def signatures(values, a, b):
    x, y = values[a], values[b]
    mask = (int(x[0] == 2) << (WIDTH*WIDTH)) | (int(y[0] == 2) << (WIDTH*WIDTH + 1))
    indices = {}
    for k, val in enumerate(y):
        indices[val] = indices.get(val, 0) | (1 << k)
    for j, val in enumerate(x):
        mask |= indices.get(val, 0) << (j*WIDTH)
    return mask


def read(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def write(path, rows):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


@cache
def grid_local_upper(s):
    # Number of (x,y) with x=0 or y=0, plus both signs of each coprime ray.
    weights = grid_order_weights()
    signed = 2*sum(w for t,w in weights.items() if s%t==0)
    return min(1,Fraction(2*s-1+signed*s, s*s))


@cache
def grid_order_weights():
    weights = {}
    for t in range(1,WIDTH+1):
        phi = sum(math.gcd(i,t)==1 for i in range(1,t+1))
        side = WIDTH//t
        primitive = sum(math.gcd(j,k)==1 for j in range(1,side+1) for k in range(1,side+1))
        weights[t] = phi*primitive
    return weights


def analyze():
    truth = [r for r in read(REF/"pairproof/inputs.tsv") if r["panel"] in ("e","f")]
    historic = read(REF/"cofactor_strategy/study-training.tsv.gz")
    direct = read(REF/"cofactor_strategy/follow-train-calls.tsv.gz")
    stages = {}
    costs = {}
    for r in historic:
        if r["hit"] == "1":
            stages.setdefault(r["n_hex"], set()).add(r["stage"])
    for r in direct:
        assert r["stage"] == "general"
        costs.setdefault(r["n_hex"], []).append(int(r["wall_ns"]))
    assert len(truth) == len(costs) == 384
    menu = {d: bases(d) for d in FIELDS}
    keys = ["endpoint_same", "endpoint_diverse", "pair_original", "paired_same",
            "paired_diverse", "all_pairs_same", "all_pairs_four_fields", "cado",
            "cado_or_all_pairs"]
    hist = []
    model = []
    for idx, row in enumerate(truth):
        n = int(row["n_hex"], 16)
        p, q = (int(row[k], 16) for k in ("p_hex","q_hex"))
        assert n == p*q
        flags = dict.fromkeys(keys, False)
        mask_strings = []
        endpoint_misses = []
        grid_miss_lowers = []
        residuals = []
        for d, points in menu.items():
            local = []
            orders = []
            for prime in (p,q):
                chi = pow(d%prime, (prime-1)//2, prime)
                h = prime-(1 if chi == 1 else -1)
                assert chi in (1,prime-1)
                local.append([traces(prime, d, a, M % h) for a in points])
                orders.append(h//math.gcd(h,M))
            sp,sq = orders
            residuals.append(f"{sp},{sq}")
            endpoint_misses.append(1 - Fraction(sp+sq-2,sp*sq))
            # A split implies at least one local collision; local samples independent by CRT.
            grid_miss_lowers.append((1-grid_local_upper(sp))*(1-grid_local_upper(sq)))
            end = [(x[0]==2) != (y[0]==2) for x,y in zip(*local)]
            flags["endpoint_same"] |= d==-1 and any(end)
            flags["endpoint_diverse"] |= any(end[:2])
            this_field = 0
            for bit,(a,b) in enumerate(itertools.combinations(range(8),2)):
                found = signatures(local[0],a,b) != signatures(local[1],a,b)
                if idx == 0:
                    direct_n = [traces(n,d,points[t],M) for t in (a,b)]
                    diffs = [direct_n[0][0]-2, direct_n[1][0]-2]
                    diffs.extend(x-y for x in direct_n[0] for y in direct_n[1])
                    assert found == any(1 < math.gcd(v,n) < n for v in diffs)
                if found:
                    this_field |= 1 << bit
                    flags["all_pairs_four_fields"] = True
                    flags["all_pairs_same"] |= d == -1
                    flags["paired_same"] |= d == -1 and b == a+1 and a%2 == 0
                    flags["paired_diverse"] |= (a,b) == (0,1)
                    flags["pair_original"] |= d == -1 and (a,b) == (0,1)
            mask_strings.append(f"{this_field:07x}")
        nhex = row["n_hex"]
        existing = stages.get(nhex,set())
        assert flags["pair_original"] == ("cross12" in existing)
        flags["cado"] = bool(existing & CADO)
        flags["cado_or_all_pairs"] = flags["cado"] or flags["all_pairs_four_fields"]
        assert len(costs[nhex])==3
        hist.append(dict(n_hex=nhex, panel=row["panel"], bits=row["bits"], shape=row["shape"],
                         median_tail_ns=int(median(costs[nhex])), pair_masks=",".join(mask_strings),
                         **{k:int(v) for k,v in flags.items()}))
        model.append(dict(n_hex=nhex, residual_orders=";".join(residuals),
                          all_same_unrestricted_saturation=int(residuals[0]=="1,1"),
                          expected_endpoint_same=float(1-endpoint_misses[0]**8),
                          expected_endpoint_diverse=float(1-math.prod(endpoint_misses)**2),
                          bounded_grid_same=float(1-grid_miss_lowers[0]**4),
                          bounded_grid_diverse=float(1-math.prod(grid_miss_lowers))))
    out = []
    for name in ("all","p20","p26","p32","balanced","96","112","128"):
        group = [r for r in hist if name in ("all",r["shape"],r["bits"])]
        for method in keys:
            total = sum(r["median_tail_ns"] for r in group)
            misses = sum(r["median_tail_ns"] for r in group if not r[method])
            out.append(dict(group=name,method=method,inputs=len(group), hits=sum(r[method] for r in group),
                            outside_cado=sum(r[method] and not r["cado"] for r in group),
                            baseline_ns=total,unavoidable_tail_ns=misses,
                            zero_cost_search_ceiling=f"{total/misses:.5f}" if misses else "inf"))
    write(HERE/"geometry-inputs.tsv",hist)
    write(HERE/"geometry-model.tsv",model)
    write(HERE/"geometry-summary.tsv",out)
    print(menu)
    print(*out[:len(keys)],sep="\n")


if __name__ == "__main__":
    analyze()
