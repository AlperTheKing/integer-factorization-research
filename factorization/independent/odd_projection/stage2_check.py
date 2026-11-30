"""Independently verify stage2-cases.tsv by exhausting the classical prime interval on N."""
import argparse
import csv
from functools import cache
from math import gcd, isqrt, lcm
from pathlib import Path


HERE = Path(__file__).resolve().parent
BASES = (2, 3, 5, 7, 11)
B1 = 1024
BOUNDS = (B1, 4096, 16384, 65536, 262144, 1048576)
EXPONENT = lcm(*range(1, B1 + 1))


def table(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def stage2_primes(limit):
    sieve = bytearray(b"\x01") * (limit + 1)
    for p in range(2, isqrt(limit) + 1):
        if sieve[p]:
            start = p * p
            sieve[start::p] = bytes((limit - start) // p + 1)
    return [p for p in range(B1 + 1, limit + 1) if sieve[p]]


def direct(n, h, jumps, biggest_gap):
    # This routine has no access to p, q or any predicted endpoint.
    g = gcd(h - 1, n)
    if g != 1:
        return [] if g == n else [(1, g)]
    gaps = [pow(h, i, n) for i in range(biggest_gap + 1)]
    value = pow(h, B1, n)
    found = []
    for start in range(0, len(jumps), 256):
        block = jumps[start:start + 256]
        product = 1
        for _, delta in block:
            value = value * gaps[delta] % n
            product = product * (value - 1) % n
        if gcd(product, n) > 1:
            for ell, _ in block:
                g = gcd(pow(h, ell, n) - 1, n)
                if 1 < g < n:
                    found.append((ell, g))
    return found


@cache
def prime_divisors(n):
    divisors = []
    d = 2
    while d * d <= n:
        if n % d == 0:
            divisors.append(d)
            while n % d == 0:
                n //= d
        d = 3 if d == 2 else d + 2
    if n > 1:
        divisors.append(n)
    return divisors


def residual_order(h, p):
    limit = (p - 1) // gcd(EXPONENT, p - 1)
    order = limit
    for ell in prime_divisors(limit):
        while order % ell == 0 and pow(h, order // ell, p) == 1:
            order //= ell
    assert pow(h, order, p) == 1
    assert all(pow(h, order // ell, p) != 1 for ell in prime_divisors(order))
    return order


def parse(cell):
    if cell == "-":
        return []
    fields = (item.split(":") for item in cell.split(","))
    return [(int(ell), int(factor, 16)) for ell, factor in fields]


def check(rows, panel):
    primes = stage2_primes(BOUNDS[-1])
    jumps = list(zip(primes, (ell - prev for prev, ell in zip([B1] + primes, primes))))
    largest_gap = max(delta for _, delta in jumps)
    for r in rows:
        n = int(r["n_hex"], 16)
        p, q = panel[r["n_hex"]]
        assert p != q and p * q == n
        for a in BASES:
            recorded = parse(r[f"base{a}"])
            h = pow(a, EXPONENT, n)
            direct_hits = direct(n, h, jumps, largest_gap)
            assert direct_hits == [x for x in recorded if x[0] <= BOUNDS[-1]], (n, a)
            orders = [residual_order(h, prime) for prime in (p, q)]
            candidates = sorted(set(orders))
            if 1 in candidates:
                candidates = [1]
            else:
                candidates = [d for d in candidates if d > B1 and prime_divisors(d) == [d]]
            unbounded = [(d, gcd(pow(h, d, n) - 1, n)) for d in candidates]
            assert [x for x in unbounded if 1 < x[1] < n] == recorded, (n, a, orders)


def pair_witness(n, factors):
    odd_exp = lcm(*range(1, B1 + 1, 2))
    exps = [gcd(odd_exp, p - 1) for p in factors]
    buckets = [{}, {}]
    for x in [1, -1, *range(2, 16385)]:
        for p, e, seen in zip(factors, exps, buckets):
            image = pow(x, e, p)
            y = seen.setdefault(image, x)
            if x != y:
                g = gcd(pow(x, odd_exp, n) - pow(y, odd_exp, n), n)
                if 1 < g < n:
                    full_gcd = gcd(pow(x, EXPONENT, n) - pow(y, EXPONENT, n), n)
                    return y, x, f"{g:x}", f"{full_gcd:x}"
    raise ValueError(f"No proper collision on {n:x}")


def ratio_controls(rows, panel):
    print("bits\tn_hex\tfirst_a\tfirst_b\todd_factor_hex\teven_factor_hex")
    for r in rows:
        if int(r["proper_pairs"]) > 0:
            n = int(r["n_hex"], 16)
            pair = pair_witness(n, panel[r["n_hex"]])
            print(r["bits"], r["n_hex"], *pair, sep="\t")


def exceptions(rows, panel):
    print("bits\tn_hex\tfirst_a\tfirst_b\tfactor_hex\teven_factor_hex\tbase\torder_p\torder_q")
    for r in rows:
        if int(r["proper_pairs"]) == 0 or any(parse(r[f"base{a}"]) for a in BASES):
            continue
        n = int(r["n_hex"], 16)
        factors = panel[r["n_hex"]]
        pair = pair_witness(n, factors)
        for a in BASES:
            h = pow(a, EXPONENT, n)
            orders = [residual_order(h, p) for p in factors]
            print(r["bits"], r["n_hex"], *pair, a, *orders, sep="\t")


def summary(rows):
    print("B2\tbases\tclassical_hits\tboth\tclassical_only\tpair_only\tneither")
    for bound in (*BOUNDS, None):
        for bases in (BASES[:1], BASES):
            counts = [0] * 4
            for r in rows:
                classical = any(bound is None or d <= bound for a in bases for d, _ in parse(r[f"base{a}"]))
                pair = int(r["proper_pairs"]) > 0
                counts[2 * classical + pair] += 1
            neither, pair_only, classical_only, both = counts
            print(bound or "unbounded", ",".join(map(str, bases)), both + classical_only,
                  both, classical_only, pair_only, neither, sep="\t")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="also verify all bounded and unbounded witnesses")
    outputs = parser.add_mutually_exclusive_group()
    outputs.add_argument("--exceptions", action="store_true", help="print certificates for pair-only exceptions")
    outputs.add_argument("--pairs", action="store_true", help="replay each pair hit with the full stage-one exponent")
    args = parser.parse_args()
    cases = table(HERE / "stage2-cases.tsv")
    panel_rows = table(HERE.parent.parent / "reference104/matched_new-inputs.tsv")
    panel = {r["n_hex"]: (int(r["p_hex"], 16), int(r["q_hex"], 16)) for r in panel_rows}
    assert len(cases) == len(panel) == 132 and set(panel) == {r["n_hex"] for r in cases}
    if args.verify:
        check(cases, panel)
    if args.exceptions:
        exceptions(cases, panel)
    elif args.pairs:
        ratio_controls(cases, panel)
    else:
        summary(cases)
