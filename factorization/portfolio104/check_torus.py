"""Check the actual scalar torus split against arithmetic in quadratic rings.

Run: python3 check_torus.py TORUS_OBJECT LIMB2_OBJECT
The two objects must be the ones linked into the benchmark.
"""
import argparse
import itertools
import math
import os
import subprocess
import tempfile
from pathlib import Path


M = math.lcm(*range(1, 65))
EXPONENTS = {30 * k + sign * j for k in range(2, 52)
             for j in (1, 7, 11, 13) for sign in (-1, 1)}
SMALL = {
    2: {2: 1153, 53: 117977, 67: 401, 73: 439, 127: 761, 149: 1787,
        151: 907, 1531: 9187, 1543: 9257},
    6: {2: 6529, 53: 78653, 67: 937, 73: 293, 127: 1523, 149: 1787,
        151: 2113, 1531: 3061, 1543: 6173},
}
LARGE = (4455113940832543, 3427716353928127, 3646641264031303,
         4302844029893527, 3571006353623887, 4033306840113259,
         4503591171653633, 4503589561040897, 4503588487299073)
BRIDGE = r"""
#include <inttypes.h>
#include <stdio.h>
typedef __uint128_t Word;
extern Word torus_split(Word n, unsigned numerator);
int main(void) {
    uint64_t high, low;
    unsigned numerator;
    while (scanf("%u %" SCNx64 " %" SCNx64, &numerator, &high, &low) == 3) {
        Word d = torus_split(((Word)high << 64) | low, numerator);
        printf("%" PRIx64 " %016" PRIx64 "\n", (uint64_t)(d >> 64), (uint64_t)d);
    }
    return ferror(stdin) || ferror(stdout);
}
"""


def small_prime(p):
    return p > 1 and all(p % d for d in range(2, math.isqrt(p) + 1))


def certify(p):
    if p < 1_000_000:
        assert small_prime(p)
        return
    # Pocklington with the smooth part of p-1. The test fixtures are small
    # enough that all prime factors used in this certificate admit trial proof.
    rest = p - 1
    primes = []
    for q in range(2, 1544):
        if rest % q:
            continue
        assert small_prime(q)
        primes.append(q)
        while rest % q == 0:
            rest //= q
    assert ((p - 1) // rest) ** 2 > p
    for q in primes:
        assert any(pow(a, p - 1, p) == 1
                   and math.gcd(pow(a, (p - 1) // q, p) - 1, p) == 1
                   for a in range(2, 100))


def multiply(x, y, p, t):
    # Pair (a,b) represents a + b*X subject to X^2 = t*X - 1.
    a, b = x
    c, d = y
    return (a * c - b * d) % p, (a * d + b * c + t * b * d) % p


def power(x, k, p, t):
    result = (1, 0)
    while k:
        if k & 1:
            result = multiply(result, x, p, t)
        x = multiply(x, x, p, t)
        k >>= 1
    return result


def group_order(p, numerator):
    inv7 = pow(7, -1, p)
    t = numerator * inv7 % p
    disc = (t * t - 4) % p
    d, scale = (-3, 8) if numerator == 2 else (-10, 4)
    assert disc == d * (scale * inv7) ** 2 % p
    character = pow(disc, (p - 1) // 2, p)
    assert character in (1, p - 1)
    order = p - (1 if character == 1 else -1)
    assert power((0, 1), order, p, t) == (1, 0)
    if numerator == 2:
        assert order % 6 == 0
    return t, order


def profile(p, numerator):
    t, order = group_order(p, numerator)
    beta = power((0, 1), M, p, t)
    if beta == (1, 0):
        return 1, set()
    if beta == (p - 1, 0):
        return 2, set()
    value = (1, 0)
    for r in range(1, min(max(EXPONENTS), order) + 1):
        value = multiply(value, beta, p, t)
        if value == (1, 0):
            return r, {e for e in EXPONENTS if e % r == 0}
    return None, set()


def allowed(p, q, left, right):
    # The first two endpoint GCDs run in order. In stage 2 each trace
    # equality means beta^(30k-j)=1 OR beta^(30k+j)=1. Native recovery
    # can separate those signs even for a saturated block and term.
    for endpoint in (1, 2):
        a, b = left[0] == endpoint, right[0] == endpoint
        if a or b:
            return {0} if a and b else {p if a else q}
    a, b = left[1], right[1]
    choices = set()
    if a - b:
        choices.add(p)
    if b - a:
        choices.add(q)
    return choices or {0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("torus_object", type=Path)
    parser.add_argument("limb2_object", type=Path)
    args = parser.parse_args()
    cases = []
    group_checks = 0
    for p in range(3, 2501, 2):
        if p == 7 or not small_prime(p):
            continue
        for numerator, singular in ((2, 3), (6, 5)):
            if p != singular:
                group_order(p, numerator)
                group_checks += 1
    for numerator in (2, 6):
        primes = sorted(set(LARGE) | set(SMALL[numerator].values()) | {11, 13, 17, 65537})
        profiles = {}
        for p in primes:
            certify(p)
            profiles[p] = profile(p, numerator)
            cases.extend([(numerator, p, {0}), (numerator, p*p, {0, p})])
            if p**3 < 1 << 104:
                cases.append((numerator, p**3, {0, p, p*p}))
        for r, p in SMALL[numerator].items():
            assert profiles[p][0] == r, (numerator, p, r)
        assert any(profiles[p][0] == 1 for p in LARGE)
        assert any(not profiles[p][1] and profiles[p][0] not in (1, 2) for p in LARGE)
        for p, q in itertools.combinations(primes, 2):
            cases.append((numerator, p*q, allowed(p, q, profiles[p], profiles[q])))
        # The first shared trace collision for orders 53 and 67 is at
        # 30*2-7 and 30*2+7. An undivided product GCD loses both.
        p, q = SMALL[numerator][53], SMALL[numerator][67]
        assert allowed(p, q, profiles[p], profiles[q]) == {p, q}
    assert any(n.bit_length() == 104 and 0 not in valid for _, n, valid in cases)
    rows = "".join(f"{a} {n >> 64:x} {n & (2**64-1):x}\n" for a, n, _ in cases)
    with tempfile.TemporaryDirectory() as tmp:
        bridge = Path(tmp) / "bridge.c"
        exe = Path(tmp) / "check"
        bridge.write_text(BRIDGE)
        subprocess.run([os.environ.get("CC", "cc"), "-std=c11", str(bridge),
                        str(args.torus_object), str(args.limb2_object), "-o", str(exe)], check=True)
        run = subprocess.run([exe], input=rows, capture_output=True, text=True, check=True)
    results = run.stdout.splitlines()
    assert len(results) == len(cases)
    forced = 0
    for line, (a, n, valid) in zip(results, cases):
        hi, lo = line.split()
        answer = int(hi, 16) << 64 | int(lo, 16)
        assert answer == 0 or (1 < answer < n and n % answer == 0)
        assert answer in valid, (a, n, answer, sorted(valid))
        forced += 0 not in valid
    print(f"{group_checks} group identities; {len(cases)} native calls passed "
          f"({forced} forced proper splits, up to 104 bits)")


if __name__ == "__main__":
    main()
