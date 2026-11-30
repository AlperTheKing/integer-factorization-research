"""Exact local probabilities and public replay for cubic conjugate collisions."""
import argparse
import csv
import hashlib
import itertools
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from math import gcd, lcm, prod
from pathlib import Path
from statistics import median


BOUNDS = (64, 256, 1024)
ONE = (1, 0, 0)
POLICIES = ("cubic", "scalar3", "scalar3_anchor", "upper1", "upper16", "upper_raw1", "upper_raw16")


def mul(x, y, n):
    a, b, c = x
    d, e, f = y
    q3, q4 = b*f + c*e, c*f
    return ((a*d + q3 - q4) % n,
            (a*e + b*d + 2*q3 - q4) % n,
            (a*f + b*e + c*d - q3 + 3*q4) % n)


def power(x, e, n):
    y = ONE
    while e:
        if e & 1:
            y = mul(y, x, n)
        x = mul(x, x, n)
        e >>= 1
    return y


def norm(x, n):
    # Determinant of multiplication by x in the power basis.
    a, b, c = x
    d, e, f = mul(x, (0, 1, 0), n)
    g, h, i = mul(x, (0, 0, 1), n)
    return (a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)) % n


def collision_tests(x, n):
    _, b, c = x
    return (gcd(b, c, n), gcd(b**3 - 2*b*b*c - b*c*c + c**3, n))


def local_cubic(p, m):
    s = Fraction(gcd(m, p-1), p-1)
    t = Fraction(gcd(m, p*p+p+1), p*p+p+1)
    split = (1-3*s+2*s*s, 3*s*(1-s), s*s)
    inert = (1-t, Fraction(0), t)
    # On raw uniform ring draws even a single nonunit is credited as a full hit.
    unit_miss = min(split[0], inert[0])
    raw_miss = min(Fraction(p-1, p)**3 * split[0], Fraction(p**3-1, p**3) * inert[0])
    return (split if p % 7 in (1, 6) else inert), unit_miss, raw_miss


def local_scalar(p, m, slots):
    h = (p-1) // gcd(m, p-1)
    # Probabilities of each individual labeled equality partition. Anchor 1
    # or an unrestricted first point give the same distribution of partitions.
    return [Fraction(prod(h-j for j in range(1, k)), h**(slots-1))
            for k in range(1, slots+1)]


def probabilities(p, q, m):
    a, unit_p, raw_p = local_cubic(p, m)
    b, unit_q, raw_q = local_cubic(q, m)
    out = {"cubic": 1-sum(x*y for x, y in zip(a, b, strict=True))}
    for name, slots, counts in (("scalar3", 3, (1, 3, 1)), ("scalar3_anchor", 4, (1, 7, 6, 1))):
        a = local_scalar(p, m, slots)
        b = local_scalar(q, m, slots)
        out[name] = 1-sum(j*x*y for j, x, y in zip(counts, a, b, strict=True))
    unit_miss = unit_p * unit_q
    raw_miss = raw_p * raw_q
    out.update(upper1=1-unit_miss, upper16=1-unit_miss**16,
               upper_raw1=1-raw_miss, upper_raw16=1-raw_miss**16)
    return out


def sample(n, kind):
    # Public deterministic replay, with unbiased rejection from the SHAKE stream.
    width = (n.bit_length()+7)//8
    limit = 256**width // n * n
    for counter in itertools.count():
        buf = hashlib.shake_256(f"cyclic7-106031/{kind}/{n}/{counter}".encode()).digest(3*width)
        raw = [int.from_bytes(buf[i:i+width], "big") for i in range(0, len(buf), width)]
        if max(raw) >= limit:
            continue
        x = tuple(v % n for v in raw)
        good = gcd(n, norm(x, n)) == 1 if kind == "cubic" else all(gcd(n,v) == 1 for v in x)
        if good:
            return x


def replay(n, m, x, a):
    g = collision_tests(power(x, m, n), n)
    z = tuple(pow(v, m, n) for v in a)
    def proper(divisors):
        return next((v for v in divisors if 1 < v < n), 0)
    diffs = [gcd(i-j, n) for i,j in itertools.combinations(z, 2)]
    return {"cubic": proper(g), "scalar3": proper(diffs),
            "scalar3_anchor": proper(diffs + [gcd(v-1, n) for v in z])}


def first_trial_count(data, gain):
    """First k at which the class upper bound permits a gain over this cohort."""
    scale = 1 << 256
    times = [t for t, prob in data]
    lows = [(1-prob).numerator * scale // (1-prob).denominator for t,prob in data]
    highs = [-(-(1-prob).numerator * scale // (1-prob).denominator) for t,prob in data]
    target = sum(times) * scale

    def threshold(k):
        # Each residue represents a directed fixed-point bound divided by scale.
        def contribution(lower, upper):
            el, eh = scale, scale
            power_left = k
            while power_left:
                if power_left & 1:
                    el, eh = el * lower // scale, -(-eh * upper // scale)
                lower, upper = lower * lower // scale, -(-upper * upper // scale)
                power_left >>= 1
            return el, eh
        bounds = [contribution(l,h) for l,h in zip(lows,highs,strict=True)]
        low = sum(t*x for t,(x,y) in zip(times,bounds,strict=True))
        high = sum(t*y for t,(x,y) in zip(times,bounds,strict=True))
        if gain * low > target:
            return False
        if gain * high <= target:
            return True
        raise ArithmeticError("increase fixed-point precision to certify threshold")

    hi = 1
    while not threshold(hi):
        hi *= 2
    lo = hi // 2 if hi > 1 else 0
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if threshold(mid):
            hi = mid
        else:
            lo = mid
    return hi


def exhaust():
    for p in (2, 3, 5, 13, 29):
        for m in (1, 2, 3, 6, 12):
            counts = Counter()
            for x in itertools.product(range(p), repeat=3):
                if norm(x, p) == 0:
                    continue
                _, b, c = power(x, m, p)
                # All three conjugates agree iff all coefficients of Δ vanish.
                delta = ((2*b-3*c) % p, (b+c) % p, (2*c-b) % p)
                full = delta == (0, 0, 0)
                any_equal = norm(delta, p) == 0
                g1, g2 = collision_tests((0,b,c), p)
                assert (g1 == p, g2 == p) == (full, any_equal)
                counts[2 if full else (1 if any_equal else 0)] += 1
            total = sum(counts.values())
            predicted, unit_miss, raw_miss = local_cubic(p, m)
            assert [Fraction(counts[i], total) for i in range(3)] == list(predicted)
            assert raw_miss <= Fraction(counts[0], p**3)
            assert unit_miss <= Fraction(counts[0], total)
    print("25 exact enumerations passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest", type=Path, nargs="?")
    ap.add_argument("control", type=Path, nargs="?")
    ap.add_argument("--exhaust", action="store_true")
    ap.add_argument("--cases", action="store_true")
    ap.add_argument("--thresholds", action="store_true", help="certify trial thresholds for ideal free rounds")
    args = ap.parse_args()
    if args.exhaust:
        exhaust()
        return
    with args.manifest.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    times = defaultdict(list)
    with args.control.open() as f:
        for row in csv.DictReader(f, delimiter="\t"):
            assert row["flint_fallback"] == "0"
            times[int(row["n_hex"], 16)].append(int(row["wall_ns"]))
    samples = []
    for row in rows:
        n, p, q = (int(row[k], 16) for k in ("n_hex", "p_hex", "q_hex"))
        assert n == p*q and p != q and gcd(n, 7) == 1 and len(times[n]) == 9
        samples.append((n, p, q, median(times[n]), sample(n,"cubic"), sample(n,"scalar")))
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    if args.thresholds:
        writer.writerow(("B","draws","first_k_permitting_10x","first_k_permitting_20x"))
        for bound in BOUNDS:
            m = lcm(*range(1, bound+1))
            for index, law in ((1, "uniform_units"), (2, "uniform_ring")):
                data = [(time, 1-local_cubic(p,m)[index]*local_cubic(q,m)[index])
                        for n,p,q,time,x,a in samples]
                writer.writerow([bound, law, *(first_trial_count(data, gain) for gain in (10,20))])
        return
    if args.cases:
        writer.writerow("n p q B policy expected_numerator expected_denominator factor control_ns".split())
    else:
        writer.writerow("B stratum policy inputs observed expected observed_free_speed expected_free_speed".split())
    for bound in BOUNDS:
        grouped = defaultdict(list)
        m = lcm(*range(1, bound+1))
        for n,p,q,time,x,a in samples:
            outcomes = replay(n,m,x,a)
            assert all(d in (0, p, q) for d in outcomes.values())
            probs = probabilities(p,q,m)
            for policy in POLICIES:
                prob = probs[policy]
                result = outcomes.get(policy, None)
                if args.cases:
                    writer.writerow((n,p,q,bound,policy,prob.numerator,prob.denominator,
                                     "-" if result is None else result,time))
                for group in ("all", "split_N" if n % 7 in (1,6) else "other_N"):
                    grouped[group,policy].append((time,result,prob))
        if not args.cases:
            for (group,policy), data in grouped.items():
                total = sum(t for t, _, _ in data)
                expected_work = sum(t*(1-prob) for t, _, prob in data)
                expected = sum(prob for _, _, prob in data)
                observed = sum(bool(d) for _, d, _ in data)
                actual_work = sum(t for t,d,_ in data if not d)
                modeled = policy.startswith("upper")
                writer.writerow((bound, group, policy, len(data), "-" if modeled else observed,
                                 f"{float(expected):.8f}",
                                 "-" if modeled else f"{total/actual_work:.8f}",
                                 f"{float(total/expected_work):.8f}"))


if __name__ == "__main__":
    main()
