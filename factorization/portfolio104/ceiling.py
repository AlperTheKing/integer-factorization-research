"""Optimistic time floor for an oracle choosing any tested quadratic torus shift."""

import argparse
import csv
import math
import subprocess
from collections import Counter
from functools import lru_cache
from itertools import groupby
from statistics import median

from analyze import read_results
from select_shift import ALL, M, measured_mask, trace_pair


COMPARATORS = {8: "linear-2over7", 9: "quadratic-zero", 10: "quadratic-Dickson", 11: "quadratic-trained"}
PROBE_HEADER = "input_id n_hex method_id attempted_hex divisor_hex prime_factors_hex_pow_decimal".split()
BASE = 3


def times_in_probe_order(path):
    names, cohorts, panels = read_results(path)  # includes panel hashes and raw row validation
    if names[BASE] != "YAFU-size-KMPQS" or any(names[m] != v for m, v in COMPARATORS.items()):
        raise ValueError("expected timings from the quadratic-shift corpus")
    with open(path) as f:
        raw = csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t")
        keys = [(int(r["seed"]), r["panel"], int(r["input_id"]), int(r["n_hex"], 16))
                for r in raw if int(r["method_id"]) == 0]
    # read_results concatenates cases per population in (seed, input_id) order.
    records = {}
    for group, cases in cohorts.items():
        ordered = sorted(key for key in keys if key[1] == group)
        if len(ordered) != len(cases):
            raise ValueError("inconsistent input count")
        for key, case in zip(ordered, cases):
            if key in records or key[3] != case.n:
                raise ValueError("input-to-timing mapping mismatch")
            records[key] = case
    return names, [(key, records[key]) for key in keys], panels


def element_mul(x, y, p):
    a, b = x
    c, d = y
    return (a*c - 3*b*d) % p, (a*d + b*c) % p


def power(x, e, p):
    v = (1, 0)
    while e:
        if e & 1:
            v = element_mul(v, x, p)
        x = element_mul(x, x, p)
        e >>= 1
    return v


@lru_cache(None)
def prime_events(p):
    """Return (linear hit, 65-bit shift mask), including the two stage-1 endpoints."""
    if p <= 65521:
        raise ValueError("attempted cofactor contains a small prime")
    inv7 = pow(7, -1, p)
    beta = power((inv7, 4 * inv7 % p), M, p)
    if (beta[0]**2 + 3*beta[1]**2) % p != 1:
        raise ArithmeticError("element does not have norm one")
    if beta == (1, 0) or beta == (p - 1, 0):
        linear, mask = True, ALL
    else:
        linear = False
        offsets = (1, 7, 11, 13)
        babies = [power(beta, j*j, p) for j in offsets]
        linear_babies = [power(beta, j, p) for j in offsets]
        linear_targets = {v for x, y in linear_babies for v in ((x, y), (x, -y % p))}
        stride = power(beta, 30, p)
        ordinary = element_mul(stride, stride, p)
        beta2 = element_mul(beta, beta, p)
        shift_targets = {}
        target = (1, 0)
        for a in range(64):
            shift_targets[target] = shift_targets.get(target, 0) | (1 << a)
            target = element_mul(target, beta2, p)
        c, d = element_mul(beta2, beta2, p)
        target = (c, -d % p)  # beta^(-4), the control a=-2
        shift_targets[target] = shift_targets.get(target, 0) | (1 << 64)
        mask = 0
        giant, step, acceleration = (power(beta, t, p) for t in (3600, 4500, 1800))
        for _ in range(2, 52):
            linear |= ordinary in linear_targets
            ordinary = element_mul(ordinary, stride, p)
            for baby in babies:
                if giant == baby:
                    mask = ALL
                    break
                mask |= shift_targets.get(element_mul(giant, baby, p), 0)
            giant = element_mul(giant, step, p)
            step = element_mul(step, acceleration, p)
    # Independently evaluate Lucas trace collisions for each shift, without
    # using the tuple arithmetic or the exponent-product lookup above.
    trace = trace_pair(2 * inv7 % p, M, p)[0]
    if mask != measured_mask(trace, p):
        raise ArithmeticError(f"element and trace computations disagree for p={p}")
    return linear, mask


def parse_factors(text):
    factors = {}
    for term in text.split(","):
        q, exp = term.split("^")
        p, e = int(q, 16), int(exp)
        if p < 2 or not 1 <= e <= 104 or p in factors:
            raise ValueError("invalid factor/exponent")
        factors[p] = e
    return factors


def check_probe(path, timed):
    all_primes = set()
    data = []
    observed = Counter()
    eligible = Counter()
    with open(path) as f:
        reader = csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t")
        if reader.fieldnames != PROBE_HEADER:
            raise ValueError("unexpected probe header")
        for i, (identity, rows) in enumerate(groupby(reader, key=lambda r: int(r["input_id"]))):
            if i >= len(timed) or identity != i:
                raise ValueError(f"probe index mismatch at {i}")
            key, case = timed[i]
            rows = list(rows)
            if sorted(int(r["method_id"]) for r in rows) != sorted(COMPARATORS):
                raise ValueError(f"missing or duplicated probe methods at {i}")
            factors = parse_factors(rows[0]["prime_factors_hex_pow_decimal"])
            if (math.prod(p**e for p, e in factors.items()) != case.n or
                sum(factors.values()) != case.omega or min(factors).bit_length() != case.least_bits):
                raise ValueError(f"factor reconstruction or composition mismatch at {i}")
            all_primes.update(factors)
            large = {p: e for p, e in factors.items() if p > 65521}
            rough = math.prod(p**e for p, e in large.items())
            attempted = rough if rough >= (1 << 64) and sum(large.values()) >= 2 else 0
            events = {p: prime_events(p) for p in large} if attempted else {}
            mask = 0
            for _, hit in events.values():
                mask |= hit
            for r in rows:
                m, d = int(r["method_id"]), int(r["divisor_hex"], 16)
                if (int(r["n_hex"], 16) != case.n or int(r["attempted_hex"], 16) != attempted or
                    parse_factors(r["prime_factors_hex_pow_decimal"]) != factors):
                    raise ValueError(f"probe input, factors or initial cofactor mismatch at {i}")
                supported = {p for p, (linear, hits) in events.items() if
                             (linear if m == 8 else hits & (1 << {9: 0, 10: 64, 11: 32}[m]))}
                eligible[m] += bool(supported)
                if d:
                    if not 1 < d < attempted or attempted % d or any(d % p == 0 and p not in supported for p in large):
                        raise ValueError(f"proper split unsupported by prime event at {i}, method {m}")
                    observed[m] += 1
            data.append((key, case, bool(attempted), mask))
    if len(data) != len(timed):
        raise ValueError("incomplete probe")
    return data, all_primes, observed, eligible


def certify_with_pari(program, primes):
    values = sorted(primes)
    input_text = "".join(f"print(isprime({p}))\n" for p in values)
    proc = subprocess.run([program, "-qf"], input=input_text, text=True, capture_output=True, check=True)
    if proc.stdout.split() != ["1"] * len(values):
        raise ValueError("PARI failed to certify one or more reported prime factors")


def report(names, data):
    print("clock\tseed\tpopulation\tinputs\tattempted\tunion_hits\ta32_hits\tbase_us\tbest_policy\tbest_us\t"
          "union_paid_us\tbase/union\tbest/union\ta32_paid_us\tbase/a32\tbest/a32\t"
          "union_best_per_miss_us\tbest_fixed/union_best_per_miss")
    seeds = sorted({key[0] for key, *_ in data})
    for clock, label in enumerate(("wall", "cpu")):
        for seed in [*seeds, "all"]:
            for cohort in ("uniform", "three-prime", "pooled"):
                subset = [(case, att, mask) for (s, c, _, _), case, att, mask in data
                          if (seed == "all" or seed == s) and (cohort == "pooled" or c == cohort)]
                n = len(subset)
                totals = {m: sum(median(case.samples[m][clock]) for case, _, _ in subset) for m in names}
                best = min(names, key=lambda m: totals[m])
                base = totals[BASE]
                def paid(bitmask):
                    return sum(median(case.samples[BASE][clock]) for case, _, mask in subset if not mask & bitmask)
                def ratio(x, y):
                    return f"{x/y:.4f}" if y else "inf"
                union, single = paid(ALL), paid(1 << 32)
                best_per_miss = sum(min(median(case.samples[m][clock]) for m in names)
                                    for case, _, mask in subset if not mask)
                scale = n*1000
                print(label, seed, cohort, n, sum(att for _, att, _ in subset),
                      sum(bool(mask) for _, _, mask in subset), sum(bool(mask & (1 << 32)) for _, _, mask in subset),
                      f"{base/scale:.3f}", names[best], f"{totals[best]/scale:.3f}",
                      f"{union/scale:.3f}", ratio(base, union), ratio(totals[best], union),
                      f"{single/scale:.3f}", ratio(base, single), ratio(totals[best], single),
                      f"{best_per_miss/scale:.3f}", ratio(totals[best], best_per_miss), sep="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("timing")
    parser.add_argument("probe")
    parser.add_argument("--gp", help="independently certify every unique prime factor with PARI/GP")
    args = parser.parse_args()
    names, timed, panels = times_in_probe_order(args.timing)
    data, primes, observed, eligible = check_probe(args.probe, timed)
    if args.gp:
        certify_with_pari(args.gp, primes)
    print(f"# verified {panels} hashes, {len(data)} inputs, full products/exponents from certified probe, "
          f"{len(primes)} distinct prime factors, independent_GP={bool(args.gp)}")
    for m in COMPARATORS:
        print(f"# {names[m]} eligible_inputs={eligible[m]} observed_proper_splits={observed[m]}")
    print("# Assume complete free factorization on any eligible input, pay unchanged per-input six-sample "
          "median YAFU-size-KMPQS on all misses, and charge zero for these initial torus attempts.")
    print("# The last two columns also choose the fastest of all twelve measured full methods in "
          "hindsight for each miss and each clock, using the same six-sample medians.")
    report(names, data)


if __name__ == "__main__":
    main()
