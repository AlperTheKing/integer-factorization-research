"""Count fixed-position reuse of ordinary prime roots across equal-A MPQS polynomials."""
import argparse
from collections import Counter, defaultdict
from functools import cache
from itertools import combinations
from math import comb, prod
from pathlib import Path


def read_trace(path, seed):
    cases = {}
    with path.open() as f:
        for line in f:
            if line.startswith("I "):
                _, actual, i, bits, hexd = line.split()
                i,n = int(i), int(hexd,16)
                if int(actual)!=seed or n.bit_length()!=int(bits) or i in cases:
                    raise ValueError("unexpected input header")
                cases[i] = []
            elif line.startswith("P "):
                size,disp,a,b,k,_,_,*fb = map(int,line.split()[1:])
                geometry = size,disp,a,b,k
            elif line.startswith("D "):
                ordinal,c,nfb = map(int,line.split()[1:])
                size,disp,a,b,k = geometry
                if b*b-k*n!=a*c or ordinal!=len(cases[i])+1 or len(fb[:nfb])!=nfb:
                    raise ValueError("inconsistent polynomial trace")
                ordinary = tuple(p for p in fb[:nfb] if p%2 and (a*k*n)%p)
                if len(set(ordinary))!=len(ordinary):
                    raise ValueError("repeated ordinary factor-base entry")
                cases[i].append(((n,k,a,size,disp,ordinary),b))
    if set(cases)!=set(range(33)):
        raise ValueError("expected the published 33-input seed")
    return cases


@cache
def split_root(k_n, p):
    # The two nonzero roots modulo this prime are +/-s. These factor-base
    # primes are small, so direct enumeration needs no external arithmetic.
    roots = [i for i in range(1,p) if (i*i-k_n)%p==0]
    if len(roots)!=2:
        raise ValueError("ordinary factor-base prime must split with two roots")
    return roots[0]


def visit_count(residue, p, length):
    return (length+p-1-residue)//p


def count_group(key, bs, buckets):
    n,k,a,length,disp,primes = key
    for p in primes:
        s = split_root((k*n)%p, p)
        inv = pow(a,-1,p)
        classes = Counter(b%p for b in bs)
        union = set()
        base_marks = pair_marks = 0
        for b,m in classes.items():
            r1,r2 = (disp+(s-b)*inv)%p, (disp+(-s-b)*inv)%p
            pair = visit_count(r1,p,length) + visit_count(r2,p,length)
            base_marks += m*pair
            pair_marks += pair
            union.update((r1,r2))
        emitted = sum(visit_count(r,p,length) for r in union)
        for band in ("all","3..31" if p<=31 else ">=37"):
            sums = buckets[band]
            sums["base"] += base_marks
            sums["same_pair"] += pair_marks
            sums["either_root"] += emitted
            sums["independent_pairs"] += len(bs)
            sums["distinct_pairs"] += len(classes)
            sums["distinct_roots"] += len(union)
            sums["shared_across_all"] += len(bs)>1 and len(classes)==1
            sums["multiple_groups"] += len(bs)>1
            sums["p_longer_than_interval"] += p>length


def check_group(key, bs):
    """Directly evaluate complete windows and compare with both overlap criteria."""
    n,k,a,length,disp,primes = key
    checks = 0
    for p in {min(primes), max(primes), next(p for p in primes if p>=37)}:
        s, inv = split_root(k*n%p,p), pow(a,-1,p)
        root_sets = []
        for b in bs:
            c = (b*b-k*n)//a
            direct = {i for i in range(length)
                      if (a*(i-disp)**2+2*b*(i-disp)+c)%p==0}
            roots = {(disp+(s-b)*inv)%p,(disp+(-s-b)*inv)%p}
            found = {i for r in roots for i in range(r,length,p)}
            if direct != found or len(found)!=sum(visit_count(r,p,length) for r in roots):
                raise ValueError("direct polynomial check failed")
            root_sets.append(roots)
            checks += length
        for (b,left),(c,right) in combinations(zip(bs,root_sets),2):
            delta = (b-c)%p
            overlap = 2 if delta==0 else int(delta in (2*s%p,-2*s%p))
            if len(left & right)!=overlap:
                raise ValueError("root-set overlap criterion failed")
    return checks


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("trace_dir",type=Path,help="directory of SEED-rRANK.txt files")
    ap.add_argument("--rank",type=int,choices=range(1,5),default=1)
    ap.add_argument("--check",action="store_true",help="directly evaluate selected complete windows")
    args = ap.parse_args()
    print("seed band polynomials groups multi_groups max_group base_marks "
          "same_pair_marks unique_branch_marks independent_pairs distinct_pairs "
          "distinct_roots common_to_all_prime_groups multi_prime_groups p_longer_than_interval "
          "polynomial_pairs identical_at_all_ordinary_primes")
    overall = defaultdict(Counter)
    totals = Counter()
    for seed in (105211,105223):
        rows = read_trace(args.trace_dir/f"{seed}-r{args.rank}.txt",seed)
        buckets = defaultdict(Counter)
        counts = Counter()
        checked = 0
        for polys in rows.values():
            groups = defaultdict(list)
            for key,b in polys:
                groups[key].append(b)
            counts["polynomials"] += len(polys)
            counts["groups"] += len(groups)
            counts["multi"] += sum(len(v)>1 for v in groups.values())
            counts["max_group"] = max([counts["max_group"],*(len(v) for v in groups.values())])
            for key,bs in groups.items():
                counts["poly_pairs"] += comb(len(bs),2)
                modulus = prod(key[-1])
                counts["identical"] += sum(comb(m,2) for m in Counter(b%modulus for b in bs).values())
                if args.check and not checked and len(bs)>1:
                    checked = check_group(key,bs)
                count_group(key,bs,buckets)
        if args.check:
            if not checked:
                raise ValueError("no direct check was performed")
            print(f"# {seed}: {checked} direct polynomial/prime/position checks")
        for band,b in buckets.items():
            display(seed,band,counts,b)
            overall[band].update(b)
        max_group = max(totals["max_group"],counts["max_group"])
        totals.update(counts)
        totals["max_group"] = max_group
    for band,b in overall.items():
        display("both",band,totals,b)


def display(seed,band,count,b):
    print(seed,band,count["polynomials"],count["groups"],count["multi"],count["max_group"],
          *(b[k] for k in ("base","same_pair","either_root","independent_pairs","distinct_pairs",
                           "distinct_roots","shared_across_all","multiple_groups","p_longer_than_interval")),
          count["poly_pairs"],count["identical"])


if __name__ == "__main__":
    main()
