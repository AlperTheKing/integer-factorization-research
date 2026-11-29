"""Count the centered all-root candidate union by CRT inclusion-exclusion, without scanning x."""
import argparse
import csv
from itertools import product
from math import prod
from check_search import draws, factor_base


def count(n, mode, radius=256):
    s, primes, roots = factor_base(n)
    selected = next(draws(n,1))
    residue = {}
    for mask in range(16):
        ids = [i for j,i in enumerate(selected) if mask & (1 << j)]
        m = prod(primes[i] for i in ids)
        coefficients = [(m//primes[i])*pow(m//primes[i],-1,primes[i]) for i in ids]
        xs = [sum(a*b for a,b in zip(sol,coefficients)) % m
              for sol in product(*(roots[i] for i in ids))]
        residue[mask] = m,xs

    def interval(mask, lo, hi):
        if lo > hi:
            return 0
        m, xs = residue[mask]
        return sum((hi-r)//m - (lo-1-r)//m for r in xs)

    signed, paired = 0, 0
    minimum = 3 if mode == 4 else 0
    for mask in range(16):
        if mask.bit_count() < minimum:
            continue
        h, _ = residue[mask]
        end = radius*h + h//2
        # Prescribe the EXACT gcd with M. Supersets enter with Möbius signs.
        for sup in range(16):
            if sup & mask != mask:
                continue
            sign = (-1)**((sup ^ mask).bit_count())
            signed += sign * interval(sup, -end, end)
            # f(x)=f(-2s-x). Count arguments whose partner is also in
            # the same interval. A source y=0 would be its own partner.
            paired += sign * interval(sup, -end, min(end,-2*s+end))
    fixed = int(minimum == 0 and s <= radius)  # gcd(f(-s),M)=1
    if (paired-fixed) % 2 or not 0 <= fixed <= paired <= signed:
        raise ArithmeticError("inconsistent pair count")
    return signed, signed - (paired-fixed)//2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expanded")
    args = parser.parse_args()
    counts = {}
    with open(args.expanded) as src:
        for row in csv.DictReader((s for s in src if not s.startswith("#")), delimiter="\t"):
            n, mode = int(row["n_hex"],16), int(row["mode"])
            if mode not in (4,5) or (n,mode) in counts:
                raise ValueError("invalid or duplicate expanded source")
            signed, absolute = count(n,mode)
            if absolute != int(row["unique_abs_sources"]):
                raise ValueError(f"independent CRT count disagrees at {n:x}, mode {mode}")
            counts[n,mode] = (int(row["candidate_occurrences"]), signed, absolute)
    if len(counts) != 192 or {n for n,m in counts if m == 4} != {n for n,m in counts if m == 5}:
        raise ValueError("expected two modes per input for 96 inputs")
    print("mode\tinputs\toccurrences\tunique_signed\tunique_absolute")
    for mode in (4,5):
        rows = [v for (_,m),v in counts.items() if m == mode]
        print(mode,len(rows),*(sum(x) for x in zip(*rows)),sep="\t")


if __name__ == "__main__":
    main()
