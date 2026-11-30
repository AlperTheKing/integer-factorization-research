"""Finite, equal-position comparison of opposite-sign quadratic sieve rows."""
import csv
import itertools
import json
from dataclasses import asdict, dataclass
from math import gcd, isqrt, prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
RHS_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31)
BUDGETS = (8, 16, 32)


@dataclass(frozen=True)
class Row:
    k: int
    u: int
    value: int
    parity: int


def parity(value):
    v = abs(value)
    bits = int(value < 0)
    for i, prime in enumerate(RHS_PRIMES, 1):
        while v % prime == 0:
            bits ^= 1 << i
            v //= prime
    return bits if v == 1 else None


def pivot_reduce(basis, vector, mask):
    while vector:
        key = vector.bit_length()-1
        if key not in basis:
            basis[key] = (vector, mask)
            break
        old, support = basis[key]
        vector ^= old
        mask ^= support
    return vector, mask


def calculate(rows, n):
    basis = {}
    witnesses = []
    for index, r in enumerate(rows):
        assert r.u*r.u % n == r.value % n and gcd(r.u, n) == 1
        v, support = pivot_reduce(basis, r.parity, 1 << index)
        if v:
            continue
        subset = [s for i, s in enumerate(rows[:index+1]) if (support >> i) & 1]
        y2 = prod(s.value for s in subset)
        assert y2 > 0 and isqrt(y2)**2 == y2
        x = prod(s.u for s in subset) % n
        y = isqrt(y2) % n
        factor = gcd(x-y, n)
        assert pow(x, 2, n) == pow(y, 2, n)
        if 1 < factor < n:
            witnesses.append(dict(rows=[asdict(s) for s in subset], x=x, y=y, factor=factor))
    # For an odd distinct semiprime with unit roots, mixed CRT sign is a
    # homomorphism on the parity kernel. Its zero on a basis means no split.
    return len(basis), witnesses


def common_a(n):
    # Fix the nearest common split odd prime to sqrt(N)/16, before any rows.
    targets = []
    for prime in RHS_PRIMES:
        if prime % 4 != 1:
            continue
        plus = [r for r in range(1, prime) if r*r % prime == n % prime]
        minus = [r for r in range(1, prime) if r*r % prime == -n % prime]
        if plus and minus:
            targets.append((abs(16*prime-isqrt(n)), prime, min(plus), min(minus)))
    if not targets:
        return 1, 0, 0
    _, a, plus, minus = min(targets)
    return a, plus, minus


def positions(n, k, a, b, budget):
    # Positive roots of either sign of b are the absolute roots of one SIQS
    # progression u=a*x+b. Ties at the center are resolved toward lower u.
    center = isqrt(n) if k > 0 else 0
    lo = max(1, center-(budget+1)*a)
    hi = center+(budget+1)*a
    allowed = (u for u in range(lo, hi+1) if u % a in (b, -b % a))
    ordered = sorted(allowed, key=lambda u: (abs(u-center), u))[:budget]
    assert len(ordered) == budget
    output = []
    for u in ordered:
        v = u*u-k*n
        assert v % a == 0 and v != 0
        mask = parity(v)
        # Direct gcds would be a different mechanism. The same position is
        # charged even if its root is not a unit or its norm is not smooth.
        row = Row(k, u, v, mask) if mask is not None and gcd(u, n) == 1 else None
        output.append(row)
    return output


def accepted(positions):
    return [r for r in positions if r is not None]


def exhaustive_splits(rows, n):
    """An independent check for published witnesses using every available subset."""
    subsets = 0
    productive = 0
    for length in range(1, len(rows)+1):
        for chosen in itertools.combinations(rows, length):
            subsets += 1
            value = prod(r.value for r in chosen)
            if value < 0 or isqrt(value)**2 != value:
                continue
            x = prod(r.u for r in chosen) % n
            y = isqrt(value) % n
            productive += 1 < gcd(x-y, n) < n
    return dict(nonempty_subsets=subsets, productive=productive)


def main():
    primes = [p for p in range(101, 200) if all(p % q for q in range(2, isqrt(p)+1))]
    rows = []
    examples = {}
    for p, q in itertools.combinations(primes, 2):
        n = p*q
        a, b1, b2 = common_a(n)
        pos = positions(n, 1, a, b1, max(BUDGETS))
        neg = positions(n, -1, a, b2, max(BUDGETS))
        for budget in BUDGETS:
            left, right = accepted(pos[:budget//2]), accepted(neg[:budget//2])
            left_rank, left_w = calculate(left, n)
            right_rank, right_w = calculate(right, n)
            joined_rank, joined_w = calculate(left+right, n)
            _, all_pos_w = calculate(accepted(pos[:budget]), n)
            _, all_neg_w = calculate(accepted(neg[:budget]), n)
            diff = left_rank+right_rank-joined_rank
            assert diff >= 0
            pure = bool(left_w or right_w)
            pooled = bool(joined_w)
            assert not pure or pooled
            assert not (pooled and not pure) or diff > 0
            row = dict(p=p, q=q, n=n, budget=budget, a=a, b_plus=b1, b_minus=b2,
                       left_rows=len(left), right_rows=len(right), left_rank=left_rank,
                       right_rank=right_rank, pooled_rank=joined_rank,
                       cross_dimension=diff, peeled_split=int(pure), pooled_split=int(pooled),
                       positive_split=int(bool(all_pos_w)), negative_split=int(bool(all_neg_w)))
            rows.append(row)
            if pooled and not all_pos_w and not all_neg_w:
                independent = dict(positive=exhaustive_splits(accepted(pos[:budget]), n),
                                   negative=exhaustive_splits(accepted(neg[:budget]), n),
                                   pooled=exhaustive_splits(left+right, n))
                assert (independent['positive']['productive'] == independent['negative']['productive'] == 0
                        and independent['pooled']['productive'] > 0)
                examples[f'{budget}-{n}'] = dict(summary=row, positive_half=[asdict(r) for r in left],
                                                 negative_half=[asdict(r) for r in right],
                                                 independent=independent, witness=joined_w[0])
    with (HERE/'mixed_census.tsv').open('w') as stream:
        out = csv.DictWriter(stream, fieldnames=rows[0].keys(), delimiter='\t', lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
    aggregate = []
    for budget in BUDGETS:
        data = [r for r in rows if r['budget'] == budget]
        num = lambda predicate: sum(int(predicate(r)) for r in data)
        aggregate.append(dict(budget=budget, inputs=len(data),
                              units_only='full 31-smooth congruences',
                              positive=num(lambda r: r['positive_split']), negative=num(lambda r: r['negative_split']),
                              separate_halves=num(lambda r: r['peeled_split']),
                              pooled_halves=num(lambda r: r['pooled_split']),
                              extra_vs_halves=num(lambda r: r['pooled_split'] and not r['peeled_split']),
                              pooled_only_vs_positive=num(lambda r: r['pooled_split'] and not r['positive_split']),
                              positive_only_vs_pooled=num(lambda r: r['positive_split'] and not r['pooled_split']),
                              beats_both_single=num(lambda r: r['pooled_split'] and not (r['positive_split'] or r['negative_split'])),
                              loses_to_some_single=num(lambda r: not r['pooled_split'] and (r['positive_split'] or r['negative_split'])),
                              overlap_nonzero=num(lambda r: r['cross_dimension'] > 0)))
    same_root = []
    for d, e, u in [(5, 12, 13), (8, 15, 17)]:
        n = abs(d*d-e*e)
        values = [u*u-n, u*u+n]
        records = [Row(k, u, v, parity(v)) for k, v in zip([1, -1], values)]
        rank, witnesses = calculate(records, n)
        assert all(parity(v) == 2 for v in values) and rank == 1 and witnesses
        same_root.append(dict(n=n, a=d, b=e, u=u, rows=[asdict(r) for r in records],
                              factor=witnesses[0]['factor']))
    (HERE/'mixed_results.json').write_text(json.dumps(dict(summary=aggregate, witnesses=examples,
                                                        same_root=same_root),
                                                     indent=2, sort_keys=True)+'\n')
    for row in aggregate:
        print(row)


if __name__ == '__main__':
    main()
