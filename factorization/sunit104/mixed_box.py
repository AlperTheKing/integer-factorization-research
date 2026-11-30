"""Audit integer-square dependencies shared by a fixed linear box and a recorded SIQS prefix."""
import argparse
import csv
from dataclasses import dataclass
from functools import cache
import gzip
from hashlib import sha256
from math import gcd, isqrt, prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TIFA = HERE.parent / "tifa104"
sys.path.insert(0, str(TIFA))
from cofactor_study import prime_columns, read_trace

H = 4096
MAX_V = 4
LIMIT = 2*MAX_V*H


def primes_below(limit):
    prime = bytearray([1])*(limit+1)
    prime[:2] = bytes(2)
    for p in range(2, isqrt(limit)+1):
        if prime[p]:
            prime[p*p::p] = bytes((limit-p*p)//p+1)
    return tuple(i for i, is_p in enumerate(prime) if is_p)


SMALL = primes_below(LIMIT)
WORD_TRIAL = primes_below(65536)


@dataclass(frozen=True, slots=True)
class Relation:
    root: int
    value: int
    odd: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Linear:
    v: int
    d: int
    u: int
    standalone: bool
    relation: Relation


def is_square(x):
    return isqrt(x)**2 == x


def check_row(n, row):
    if (row.root**2-row.value) % n or gcd(row.root, n) != 1 or len(row.odd) != len(set(row.odd)):
        raise ValueError("invalid source identity, root or prime parity")
    signed_kernel = prod(row.odd)
    quotient, rem = divmod(row.value, signed_kernel)
    if rem or quotient <= 0 or not is_square(quotient):
        raise ValueError("signed squarefree kernel disagrees with full integer RHS")


def archive_rows(ctx, columns):
    """Return every raw row, in offered order, including repeated roots."""
    result = []
    for r in ctx.rows:
        bits = r.base_mask
        small = []
        while bits:
            j = (bits & -bits).bit_length()-1
            small.append(-1 if j == 0 else ctx.primes[j-1])
            bits &= bits-1
        row = Relation(r.root,r.value,tuple(small)+columns[r.rough])
        check_row(ctx.n,row)
        result.append(row)
    return result


@cache
def rough_support(value, odd):
    """Recover even-only prime divisors too; the square root fits a 32-bit word."""
    quotient, rem = divmod(value,prod(odd))
    if rem or not is_square(quotient):
        raise ValueError("incorrect FLINT rough parity")
    rest = isqrt(quotient)
    primes = set(odd)
    for p in WORD_TRIAL:
        if p*p > rest:
            break
        if rest % p == 0:
            primes.add(p)
            while rest % p == 0:
                rest //= p
    if rest > 1:
        primes.add(rest)
    return frozenset(primes)


def strip_interval(rest, lower, primes):
    """Fully remove each prime on its single progression in this interval."""
    for p in primes:
        for i in range((-lower) % p, len(rest), p):
            x = rest[i]
            while x % p == 0:
                x //= p
            rest[i] = x


@cache
def gap_odd(d):
    rem = abs(d)
    keys = {-1} if d < 0 else set()
    for p in SMALL:
        if p*p > rem:
            break
        while rem % p == 0:
            rem //= p
            keys.symmetric_difference_update((p,))
    if rem > 1:
        keys.add(rem)
    return frozenset(keys)


def linear_candidates(n, external_primes):
    """Complete necessary private-prime filter; prime labels may come from a full stream."""
    if n <= H:
        raise ValueError("linear box requires n above its radius")
    external = sorted({p for p in external_primes if p > LIMIT})
    all_primes = (*SMALL, *external)
    rows = []
    for v in range(1,MAX_V+1):
        lower = n*v-H
        rest = list(range(lower, lower+2*H+1))
        strip_interval(rest,lower,SMALL)
        primitive = [i for i in range(len(rest)) if i != H and gcd(i-H,v)==1]
        independent = {i for i in primitive if is_square(rest[i])}
        strip_interval(rest,lower,external)
        for i in primitive:
            if not is_square(rest[i]):
                if i in independent:
                    raise ValueError("external-prime stripping invalidated a known square")
                continue
            u, d = lower+i, i-H
            rem = u
            keys = set(gap_odd(d))
            for p in all_primes:
                if rem == 1:
                    break
                while rem % p == 0:
                    rem //= p
                    keys.symmetric_difference_update((p,))
            # Independent scalar trial divisions must give the same leftover integer.
            if rem != rest[i] or not is_square(rem):
                raise ValueError("scalar trial division and segment disagree")
            row = Relation(abs(d),u*d,tuple(sorted(keys)))
            check_row(n,row)
            rows.append(Linear(v,d,u,i in independent,row))
    return rows


def check_new_candidates(n, external, allowed):
    """Independently test every possible rescue through a direct signed-residue lookup."""
    by_position = {}
    for p in external:
        for v in range(1, MAX_V+1):
            d = -(v * (n % p)) % p
            if d > H:
                d -= p
            if 0 < abs(d) <= H and gcd(v,d)==1:
                by_position.setdefault((v,d),[]).append(p)
    base = prod(SMALL)
    rescued = set()
    for (v,d), primes in by_position.items():
        rem = n*v+d
        while (g := gcd(rem,base)) > 1:
            rem //= g
        if is_square(rem):
            continue
        for p in primes:
            while rem % p == 0:
                rem //= p
        if is_square(rem):
            rescued.add((v,d))
    if rescued != {(r.v,r.d) for r in allowed if not r.standalone}:
        raise ValueError("independent signed-residue filter disagrees with the segmented sieve")


class ParityBasis:
    def __init__(self):
        self.columns = {}
        self.pivots = {}
        self.rows = []

    @property
    def rank(self):
        return len(self.pivots)

    def add(self, row):
        mask = 0
        for key in row.odd:
            mask ^= 1 << self.columns.setdefault(key,len(self.columns))
        support = 1 << len(self.rows)
        self.rows.append(row)
        while mask:
            j = mask.bit_length()-1
            if j not in self.pivots:
                self.pivots[j] = mask,support
                return 0
            m,s = self.pivots[j]
            mask ^= m
            support ^= s
        return support


def square_gcd(n, rows, support):
    """Return gcds for both root signs after reconstructing the full signed product."""
    lhs, rhs = 1, 1
    while support:
        j = (support & -support).bit_length()-1
        row = rows[j]
        lhs = lhs*row.root % n
        rhs *= row.value
        support &= support-1
    if rhs <= 0 or not is_square(rhs):
        raise ValueError("dependent row product is not a positive integer square")
    rhs = isqrt(rhs) % n
    if (lhs**2-rhs**2) % n:
        raise ValueError("square roots disagree modulo the input")
    return gcd(lhs-rhs,n),gcd(lhs+rhs,n)


def positive_control():
    n = 667
    # A constructed quadratic identity and one primitive linear row.
    # Both RHS have the same true squarefree kernel; either row alone is independent.
    assert 1335**2 - 2669*n == 2002 and 693-n == 26
    keys = (2,7,11,13)
    toy = [Relation(1335,2002,keys), Relation(26,693*26,keys)]
    for row in toy:
        check_row(n,row)
    b = ParityBasis()
    assert b.add(toy[0]) == 0 and b.add(toy[1]) == 3
    assert set(square_gcd(n,b.rows,3)) == {23,29}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("prime_oracle",type=Path)
    a = p.parse_args()
    positive_control()
    trace = TIFA/"cofactor-low8.txt.gz"
    if sha256(trace.read_bytes()).hexdigest() != "66fc43b38c21ee14b96c5264131af29ffdab37edf891f8ea9d98a4093cd100eb":
        raise ValueError("unexpected archive")
    cases = read_trace(trace)
    with (TIFA/"cofactor-early.tsv").open() as f:
        expected = {int(r["n_hex"],16):r for r in csv.DictReader(f,delimiter="\t") if r["threshold_drop"]=="8"}
    with gzip.open(HERE/"box-cases.tsv.gz","rt") as f:
        prior = {int(r["n_hex"],16):r for r in csv.DictReader(f,delimiter="\t")
                 if r["repeat"]=="0" and r["arm"]=="box"}
    if len(cases)!=16 or {ctx.n for ctx in cases}!=set(expected):
        raise ValueError("incorrect case panel")
    columns = prime_columns(a.prime_oracle, (r.rough for ctx in cases for r in ctx.rows))
    out = csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    out.writerow(("n_hex bits archive_rows archive_rank external_primes_above_limit box_rows "
                  "standalone_keep combined_keep private_dropped combined_rank combined_nullity "
                  "mixed_dependencies splitting_dependencies factor_hex").split())
    for ctx in cases:
        old = archive_rows(ctx,columns)
        b = ParityBasis()
        if len({r.root for r in old})!=len(old):
            raise ValueError("quarter-prefix archive unexpectedly has duplicate roots")
        for row in old:
            if b.add(row):
                raise ValueError("quarter-prefix archive contains a dependency")
        claimed = expected[ctx.n]
        if len(old)!=int(claimed["candidates"]) or b.rank!=int(claimed["exact_rank"]):
            raise ValueError("archived rank mismatch")
        big = {p for r in ctx.rows for p in rough_support(r.rough,columns[r.rough]) if p>LIMIT}
        if max(ctx.primes)>LIMIT:
            raise ValueError("factor base extends beyond determinant cutoff")
        added = linear_candidates(ctx.n,big)
        check_new_candidates(ctx.n,big,added)
        single = sum(x.standalone for x in added)
        if single!=int(prior[ctx.n]["eligible"]):
            raise ValueError("standalone determinant oracle mismatch")
        mixed = productive = 0
        first_factor = 0
        old_mask = (1<<len(old))-1
        for row in added:
            dep = b.add(row.relation)
            if dep:
                mixed += bool(dep & old_mask)
                gs = square_gcd(ctx.n,b.rows,dep)
                if any(1<g<ctx.n for g in gs):
                    if set(gs)!={int(prior[ctx.n][k],16) for k in ("p_hex","q_hex")}:
                        raise ValueError("extracted factor differs from the labels")
                    productive += 1
                    first_factor = first_factor or min(gs)
        full = int(prior[ctx.n]["rows"])
        out.writerow([f"{ctx.n:x}",ctx.n.bit_length(),len(old),len(old),len(big),full,
                      single,len(added),full-len(added),b.rank,len(b.rows)-b.rank,mixed,
                      productive,f"{first_factor:x}" if first_factor else "-"])


if __name__ == "__main__":
    main()
