"""Choose a quadratic shift by exact divisibility on frozen synthetic prime samples.

For alpha + 1/alpha = 2/7 over F_(p^2), beta = alpha^M. Its order divides
L = (p - (-3|p)) / gcd(M, p - (-3|p)). Over this field V_u = V_v exactly
when beta^(u-v) = 1 or beta^(u+v) = 1: set z=beta^u, w=beta^v and factor
(z-w)(z-1/w). Thus a divisor test by L suffices, and by ord(beta) is exact.
All primes sampled are >65521, including neither ramified nor denominator primes.
The quadratic is the Dickson polynomial D_2(t,a/2). See Brent, Kruppa and
Zimmermann, "FFT extension for algebraic-group factorization algorithms",
section 8.2.4, https://maths-people.anu.edu.au/~brent/pd/rpb264.pdf .
"""

import hashlib
import math
from functools import lru_cache


WIDTHS = range(17, 37)
CANDIDATES = range(64)
SHIFTS = (*CANDIDATES, -2)
ALL = (1 << len(SHIFTS)) - 1
M = math.lcm(*range(1, 65))
GIANTS = [(30 * k)**2 for k in range(2, 52)]
BABIES = [j*j for j in (1, 7, 11, 13)]
DIFFERENCES = [g-b for g in GIANTS for b in BABIES]
SUMS = [g+b for g in GIANTS for b in BABIES]
assert min(DIFFERENCES) > 0 and min(SUMS) > 2 * max(SHIFTS)


def trial_primes():
    limit = 1 << 18  # sqrt(2^36)
    sieve = bytearray([1]) * (limit + 1)
    for p in range(2, math.isqrt(limit) + 1):
        if sieve[p]:
            sieve[p*p::p] = bytes((limit - p*p) // p + 1)
    return [p for p in range(2, limit + 1) if sieve[p]]


PRIMES = trial_primes()


def prime(n):
    for p in PRIMES:
        if p*p > n:
            break
        if n % p == 0:
            return n == p
    return n >= 2


def splitmix(seed):
    mask = (1 << 64) - 1
    while True:
        seed = (seed + 0x9e3779b97f4a7c15) & mask
        z = ((seed ^ (seed >> 30)) * 0xbf58476d1ce4e5b9) & mask
        z = ((z ^ (z >> 27)) * 0x94d049bb133111eb) & mask
        yield z ^ (z >> 31)


def sample(seed, per_width):
    rng = splitmix(seed)
    values = []
    for bits in WIDTHS:
        top = 1 << (bits - 1)
        for _ in range(per_width):
            while True:
                p = top | (next(rng) & (top - 1)) | 1
                if prime(p):
                    values.append(p)
                    break
    return values


def remaining_order(p):
    group = p - (1 if p % 3 == 1 else -1)
    return group // math.gcd(group, M)


@lru_cache(None)
def coverage(order):
    """Return disjoint stage-1/common/shift-only class and a union of shifts."""
    if order <= 2:
        return "stage1", ALL
    if order % 2 == 0 or order > max(SUMS) + 4:
        return "shift", 0
    if any(d % order == 0 for d in DIFFERENCES):
        return "difference", ALL
    mask = 0
    for s in SUMS:
        # Solve 2a = s (mod order) once; all these orders are odd.
        r = s % order
        first = (r + (order if r & 1 else 0)) // 2
        for a in range(first, 64, order):
            mask |= 1 << a
        if (s + 4) % order == 0:
            mask |= 1 << 64  # fixed D_2(t,-1) control, outside search
    return "shift", mask


def trace_pair(x, exponent, p):
    """Return V_exponent(x), V_(exponent+1)(x)."""
    a, b = 2, x
    for digit in bin(exponent)[2:]:
        middle = (a*b - x) % p
        if digit == "0":
            a, b = (a*a - 2) % p, middle
        else:
            a, b = middle, (b*b - 2) % p
    return a, b


def prime_divisors(n):
    for q in PRIMES:
        if q*q > n:
            break
        if n % q == 0:
            yield q
            while n % q == 0:
                n //= q
    if n > 1:
        yield n


def exact_order(trace, bound, p):
    order = bound
    for q in prime_divisors(bound):
        while order % q == 0 and trace_pair(trace, order // q, p)[0] == 2:
            order //= q
    if trace_pair(trace, order, p)[0] != 2:
        raise ArithmeticError("group order did not annihilate the element")
    return order


def shifted_traces(x, t, p):
    # Start at exponent t+2 (the control a=-2) and descend by the recurrence.
    v, after = trace_pair(x, t + 2, p)
    control = v
    for a in range(-2, 64):
        if a >= 0:
            yield v
        v, after = (x*v - after) % p, v
    yield control


def measured_mask(trace, p):
    if trace in (2, p - 2):
        return ALL
    baby_values = [set() for _ in SHIFTS]
    for b in BABIES:
        for i, v in enumerate(shifted_traces(trace, b, p)):
            baby_values[i].add(v)
    mask = 0
    for g in GIANTS:
        for i, v in enumerate(shifted_traces(trace, g, p)):
            if v in baby_values[i]:
                mask |= 1 << i
    return mask


def assess(values, use_exact=False):
    results = []
    for p in values:
        order = remaining_order(p)
        if use_exact:
            trace = trace_pair(2 * pow(7, -1, p) % p, M, p)[0]
            bound_mask = coverage(order)[1]
            order = exact_order(trace, order, p)
            mask = measured_mask(trace, p)
            if bound_mask & ~mask or coverage(order)[1] != mask:
                raise ArithmeticError(f"order/trace collision mismatch at p={p}")
        results.append(coverage(order))
    return results


def hits(results, i):
    return sum(bool(mask & (1 << i)) for _, mask in results)


def report(label, seed, values, results, selected):
    digest = hashlib.sha256(b"".join(p.to_bytes(8, "little") for p in values)).hexdigest()
    print(f"# {label} seed={seed} unique_primes={len(set(values))} input_sha256_le64={digest}")
    first = sum(stage == "stage1" for stage, _ in results)
    diff = sum(stage == "difference" for stage, _ in results)
    for i, a in enumerate(SHIFTS):
        flag = 1 << i
        total = hits(results, i)
        gained = sum(bool(mask & flag) and not mask & 1 for _, mask in results)
        lost = sum(bool(mask & 1) and not mask & flag for _, mask in results)
        print(label, seed, a, int(a == selected), len(values), first, diff,
              total-first-diff, total, gained, lost, sep="\t")


def main():
    train = sample(363637, 256)
    fitted = assess(train)
    selected = max(CANDIDATES, key=lambda i: hits(fitted, i))
    # The selected coefficient is frozen before generating any validation input.
    held = sample(363649, 256)
    actual = sample(363661, 32)
    print(f"# lcm_1_64={M} widths=17..36 inclusive; sampling with replacement; selected_a={selected}")
    print("# search a=0..63, maximum common-excluded hits, ties to smaller a; a=-2 is a fixed control")
    print(f"# distinct train/holdout prime overlap={len(set(train) & set(held))}; "
          f"distinct actual primes overlapping either={len(set(actual) & (set(train) | set(held)))}")
    print("sample\tseed\ta\tselected\tn\tstage1\tcommon_difference_only\tadditional\ttotal\tgained_vs_0\tlost_vs_0")
    report("training-group", 363637, train, fitted, selected)
    report("holdout-group", 363649, held, assess(held), selected)
    report("check-group", 363661, actual, assess(actual), selected)
    report("check-element", 363661, actual, assess(actual, use_exact=True), selected)


if __name__ == "__main__":
    main()
