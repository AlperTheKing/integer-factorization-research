"""Check the three word56 order stages against Python integer arithmetic."""

import collections
import ctypes
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile


BOUNDS = (7, 19, 47)
STAGES = [math.lcm(*range(1, bound + 1)) for bound in BOUNDS]


def matrix_product(x, y, n):
    a, b, c, d = x
    e, f, g, h = y
    return ((a*e + b*g) % n, (a*f + b*h) % n,
            (c*e + d*g) % n, (c*f + d*h) % n)


def lucas_trace(e, n):
    """V_e(3) is the trace of [[3,-1],[1,0]]^e (determinant one)."""
    power = (3, -1, 1, 0)
    value = (1, 0, 0, 1)
    while e:
        if e & 1:
            value = matrix_product(value, power, n)
        power = matrix_product(power, power, n)
        e //= 2
    return (value[0] + value[3]) % n


def small_prime_factors(value):
    """The stage exponents and their divisors are 47-smooth."""
    for q in range(2, BOUNDS[-1]+1):
        if value % q == 0:
            yield q
            while value % q == 0:
                value //= q
    assert value == 1


def recovery_divisors(n, exponent):
    # A collapsed stage guarantees ord_n(2) | exponent, even at prime powers.
    # Compute that exact order independently. Since 2 generates a cyclic
    # subgroup, gcd(2^k-1,n) depends only on gcd(k,ord_n(2)). All possible
    # partial gcds in a one-prime removal chain therefore occur at ord_n(2)/q^i.
    order = exponent
    for q in small_prime_factors(exponent):
        while order % q == 0 and pow(2, order // q, n) == 1:
            order //= q
    divisors = set()
    for q in small_prime_factors(order):
        k = order
        while k % q == 0:
            k //= q
            d = math.gcd(pow(2, k, n) - 1, n)
            if 1 < d < n:
                divisors.add(d)
    return divisors or {0}


def oracle(n, mode):
    for bound, exponent in zip(BOUNDS, STAGES):
        delta = lucas_trace(exponent, n) - 2 if mode == 2 else pow(2, exponent, n) - 1
        d = math.gcd(delta, n)
        if d == n:
            allowed = recovery_divisors(n, exponent) if mode == 1 else {0}
            return allowed, bound, "recovered" if allowed != {0} else "collapsed"
        if d > 1:
            return {d}, bound, "ordinary"
    return {0}, 0, "miss"


def fixtures():
    values = set(range(3, 2048, 2))
    # Different local orders cause whole-input gcds at bounds 7, 19, 47;
    # 23 and 89 both have order 11. Include powers that lift local orders.
    values.update((3*5, 157*181, 173*193, 23*89, 3**24, 5**16, 151**7,
                   151*151*157*157, 157**3*181, 173**2*193**2))
    primes = [v for v in range(3, 1000, 2)
              if all(v % p for p in range(3, math.isqrt(v) + 1, 2))]
    rng = random.Random(56201947)
    for _ in range(512):
        values.add(rng.choice(primes) * rng.choice(primes))
    for bits in (40, 48, 56):
        for offset in range(1, 128, 2):
            values.add((1 << bits) - offset)
        for _ in range(96):
            values.add(rng.getrandbits(bits) | (1 << (bits-1)) | 1)
    return sorted(values)


def main():
    cases = fixtures()
    counts = collections.Counter()
    with tempfile.TemporaryDirectory() as tmp:
        library = Path(tmp) / "ladder.so"
        option = "-dynamiclib" if sys.platform == "darwin" else "-shared"
        subprocess.run(["cc", "-O3", "-std=c11", "-fPIC", option,
                        str(Path(__file__).with_name("ladder.c")), "-o", str(library)],
                       check=True)
        ladder = ctypes.CDLL(str(library)).word56_ladder
        ladder.argtypes = (ctypes.c_uint64, ctypes.c_int)
        ladder.restype = ctypes.c_uint64
        for n in cases:
            assert 3 <= n < 1 << 56 and n % 2
            for mode in range(3):
                allowed, bound, outcome = oracle(n, mode)
                found = ladder(n, mode)
                if found not in allowed or (found and (n % found or not 1 < found < n)):
                    raise AssertionError((n, mode, bound, outcome, allowed, found))
                counts[mode, bound, outcome] += 1

    for n, bound in ((3*5, 7), (157*181, 19), (173*193, 47)):
        assert oracle(n, 0)[1:] == (bound, "collapsed")
        assert oracle(n, 1)[1:] == (bound, "recovered")
    assert oracle(23*89, 1) == ({0}, 19, "collapsed")
    for mode in range(3):
        print(f"mode {mode}:", {(b, k): c for (m, b, k), c in sorted(counts.items()) if m == mode})
    print(f"{len(cases)} distinct inputs, {3 * len(cases)} checked calls")


if __name__ == "__main__":
    main()
