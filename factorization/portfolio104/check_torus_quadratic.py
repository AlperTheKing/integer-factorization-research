"""Differential check of torus_quadratic in the objects linked by the benchmark.

Run: python3 check_torus_quadratic.py TORUS_OBJECT LIMB2_OBJECT [--shift A]
"""
import argparse
from collections import Counter
from functools import cache
import itertools
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from check_torus import LARGE, M, SMALL, certify


BRIDGE = r"""
#include <inttypes.h>
#include <stdio.h>
typedef __uint128_t Word;
extern Word torus_quadratic(Word n, int shift);
int main(void) {
    uint64_t hi, lo;
    int shift;
    while (scanf("%d %" SCNx64 " %" SCNx64, &shift, &hi, &lo) == 3) {
        Word d = torus_quadratic(((Word)hi << 64) | lo, shift);
        printf("%" PRIx64 " %016" PRIx64 "\n", (uint64_t)(d >> 64), (uint64_t)d);
    }
    return ferror(stdin) || ferror(stdout);
}
"""
OFFSETS = (1, 7, 11, 13)
EXTRA = (11, 13, 20887, 44651, 1663, 9377, 1667, 1399, 1877, 6067)


def power(x, e, p):
    # Actual elements u+v*sqrt(-3). Conjugation inverts norm-one elements.
    if e < 0:
        x = x[0], -x[1] % p
        e = -e
    a, b = 1, 0
    c, d = x
    while e:
        if e & 1:
            a, b = (a*c - 3*b*d) % p, (a*d + b*c) % p
        c, d = (c*c - 3*d*d) % p, 2*c*d % p
        e >>= 1
    return a, b


@cache
def base(p):
    certify(p)
    inv = pow(7, -1, p)
    alpha = inv, 4 * inv % p
    assert (alpha[0]**2 + 3*alpha[1]**2) % p == 1
    order = p - (1 if pow(-3, (p-1)//2, p) == 1 else -1)
    assert order % 6 == 0 and power(alpha, order, p) == (1, 0)
    return power(alpha, M, p)


@cache
def events(p, shift):
    element = base(p)
    if element in ((1, 0), (p-1, 0)):
        return (1 if element == (1, 0) else -1), {}
    babies = [power(element, j*j-shift, p) for j in OFFSETS]
    hits = {}
    for k in range(2, 52):
        giant = power(element, (30*k)**2-shift, p)
        for j, baby in zip(OFFSETS, babies):
            # The plus and minus traces agree exactly when the group elements
            # agree or are conjugates. Keep both signs for recovery checks.
            if giant[0] == baby[0]:
                mask = int(giant == baby) | (int(giant == (baby[0], -baby[1] % p)) << 1)
                assert mask
                hits[k, j] = mask
    return 0, hits


def resolve(p, q, shift):
    (left_end, left), (right_end, right) = events(p, shift), events(q, shift)
    for sign in (1, -1):
        a, b = left_end == sign, right_end == sign
        if a or b:
            return ({0} if a and b else {p if a else q}), "stage1", 0
    # A block GCD is saturated when each prime has some event in it. The
    # independent ring masks predict which strict divisor replay can expose.
    saturated = False
    for start in range(2, 52, 8):
        keys = sorted(t for t in left.keys() | right.keys() if start <= t[0] < start+8)
        if not keys:
            continue
        a, b = any(t in left for t in keys), any(t in right for t in keys)
        if not a or not b:
            return {p if a else q}, "later-after-saturation" if saturated else "block", start
        for t in keys:
            lmask, rmask = left.get(t, 0), right.get(t, 0)
            if lmask != rmask:
                if not lmask or not rmask:
                    return {p if lmask else q}, "term-replay", start
                possible = ({p} if lmask & ~rmask else set()) | ({q} if rmask & ~lmask else set())
                return possible, "sign-replay", start
        saturated = True
    return {0}, "saturated-miss" if saturated else "miss", 0


def width_pairs():
    # Pick a prime q of each needed width using Proth's criterion. Combining
    # it with two large anchors exercises a forced split at every 65..104 bits.
    anchors = (LARGE[0], LARGE[-1])
    result = set()
    for bits in range(65, 105):
        qb = bits - 52
        s = (qb+1)//2 + 1
        for c in range((1 << (qb-s))-1, 0, -2):
            q = (c << s) + 1
            if not all((p*q).bit_length() == bits and p != q for p in anchors):
                continue
            if any(pow(a, (q-1)//2, q) == q-1 for a in (3, 5, 7, 11, 13, 17, 19)):
                result.update(tuple(sorted((p, q))) for p in anchors)
                break
        else:
            raise AssertionError(f"no suitable prime fixture at {bits} bits")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("torus_object", type=Path)
    parser.add_argument("limb2_object", type=Path)
    parser.add_argument("--shift", type=int, action="append", default=[])
    parser.add_argument("--all-shifts", action="store_true")
    args = parser.parse_args()
    shifts = {-2, 0, 1, 3, 17, 32, 63, *args.shift}
    if args.all_shifts:
        shifts.update(range(64))
    if any(s != -2 and not 0 <= s <= 63 for s in shifts):
        parser.error("shift must be -2 or between 0 and 63")
    primes = sorted(set(SMALL[2].values()) | set(EXTRA) | set(LARGE))
    pairs = sorted(set(itertools.combinations(primes, 2)) | width_pairs())
    cases = []
    categories = Counter()
    forced_widths = set()
    for shift in sorted(shifts):
        for p, q in pairs:
            n = p*q
            valid, kind, block = resolve(p, q, shift)
            cases.append((shift, n, valid))
            categories[kind] += 1
            if block == 50 and 0 not in valid:
                categories["last-block"] += 1
            if 0 not in valid:
                forced_widths.add(n.bit_length())
        for p in (1153, 1663, LARGE[0], LARGE[-1]):
            cases.extend([(shift, p, {0}), (shift, p*p, {0, p})])
    assert set(range(65, 105)) <= forced_widths
    assert all(categories[kind] for kind in ("term-replay", "sign-replay", "last-block", "saturated-miss"))
    rows = "".join(f"{a} {n >> 64:x} {n & (2**64-1):x}\n" for a, n, _ in cases)
    with tempfile.TemporaryDirectory() as tmp:
        bridge, exe = Path(tmp) / "bridge.c", Path(tmp) / "check"
        bridge.write_text(BRIDGE)
        subprocess.run([os.environ.get("CC", "cc"), "-std=c11", str(bridge),
                        str(args.torus_object), str(args.limb2_object), "-o", str(exe)], check=True)
        run = subprocess.run([exe], input=rows, capture_output=True, text=True, check=True)
    lines = run.stdout.splitlines()
    assert len(lines) == len(cases)
    for line, (shift, n, valid) in zip(lines, cases):
        hi, lo = (int(x, 16) for x in line.split())
        answer = hi << 64 | lo
        assert answer == 0 or 1 < answer < n and n % answer == 0
        assert answer in valid, (shift, n, answer, sorted(valid))
    print(f"{len(cases)} native calls, {len(shifts)} shifts; forced widths 65..104; "
          f"{dict(sorted(categories.items()))}")


if __name__ == "__main__":
    main()
