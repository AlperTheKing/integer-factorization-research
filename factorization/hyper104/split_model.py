"""Exact baby-entry and giant-probe counts for the public 2^24 offset window."""
import argparse
from bisect import bisect_left
from collections import defaultdict
import csv
from dataclasses import dataclass
from functools import cache
from math import gcd, isqrt
from pathlib import Path
import sys

W = 1440
WINDOW = 1 << 24
# (extra modulus on the baby side, giant modulus)
ARMS = ((1, 1), (7, 1), (1, 7), (11, 1), (1, 11),
        (77, 1), (7, 11), (11, 7), (1, 77))
DEFAULT_INPUT = Path(__file__).resolve().parent.parent / "results/hyper104-ext-inputs.tsv"


@cache
def sums(n, m):
    """Residues x+y modulo m for xy=n; all inputs are coprime to m."""
    assert gcd(n, m) == 1
    return frozenset((x + n * pow(x, -1, m)) % m for x in range(m) if gcd(x, m) == 1)


def offsets(n, origin, extra, q):
    """Lift baby offsets from W and the coprime extra modulus by CRT."""
    m = W * extra
    left = {(u - origin) % W for u in sums(n % W, W)}
    right = {(u - origin) % extra for u in sums(n % extra, extra)}
    winv, qinv = pow(W, -1, extra), pow(q, -1, m)
    off = sorted(((a + W * ((b-a) * winv % extra)) * qinv) % m
                 for a in left for b in right)
    assert len(off) == len(set(off)) == len(left) * len(right)
    return off


def periods_approx(c, g, w, q):
    """Minimize c*k + (L*g/(q*w))/k with k positive and coprime to q."""
    num, den = WINDOW * g, q * w * c
    low = max(1, isqrt(num // den))
    high = low if low * low * den >= num else low + 1
    while gcd(low, q) != 1:
        low -= 1
    while gcd(high, q) != 1:
        high += 1
    return low if den * low * high >= num else high


def probes(lo, hi, allowed, q):
    def below(x):
        blocks, rem = divmod(x, q)
        return blocks * len(allowed) + bisect_left(allowed, rem)
    return below(hi+1) - below(lo) if hi >= lo else 0


@dataclass(frozen=True)
class Plan:
    stride: int
    babies: int
    giants: int
    negative: int
    lo: int
    hi: int
    giant_residues: tuple

    @property
    def total(self):
        return self.babies + self.giants


def plans(n, origin, extra, q):
    w = W * extra
    off = offsets(n, origin, extra, q)
    allowed = {(s-origin) % q for s in sums(n % q, q)}
    @cache
    def phases(m_mod_q):
        return tuple(i for i in range(q) if i * m_mod_q % q in allowed)

    def plan(k):
        m = k * w
        # All candidate strides actually visited on the manifest fit in the window.
        assert m <= WINDOW and gcd(m, q) == 1
        lo = -(q * ((k-1) * w + off[-1]) // m)
        hi = (WINDOW-1-q*off[0]) // m
        giant = phases(m % q)
        return Plan(m, k*len(off), probes(lo, hi, giant, q),
                    probes(lo, min(hi, -1), giant, q), lo, hi, giant)

    approximate = plan(periods_approx(len(off), len(allowed), w, q))
    best = approximate
    # For larger k the babies alone exceed the incumbent count. With q=1,
    # M>L would store every admissible offset z<L and is also dominated here.
    stop = best.total // len(off)
    assert (stop+1)*w <= WINDOW
    for k in range(1, stop+1):
        if gcd(k, q) == 1:
            candidate = plan(k)
            if (candidate.total, candidate.stride) < (best.total, best.stride):
                best = candidate
    return approximate, best


def stopped(plan, z, q):
    if z >= WINDOW:
        return plan.giants
    j = z * pow(q, -1, plan.stride) % plan.stride
    i = (z-q*j) // plan.stride
    assert i*plan.stride+j*q == z and plan.lo <= i <= plan.hi
    assert i % q in plan.giant_residues
    return probes(plan.lo, i, plan.giant_residues, q)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, nargs="?", default=DEFAULT_INPUT)
    parser.add_argument("--cases", action="store_true", help="emit all individual counts")
    args = parser.parse_args()
    output = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    sums_by_arm = defaultdict(lambda: [0]*9)
    if args.cases:
        output.writerow("seed id bits panel policy baby_extra giant_q stride babies giants_full giants_negative giants_stop offset hit".split())
    with args.manifest.open() as f:
        for row in csv.DictReader(f, delimiter="\t"):
            n = int(row["n_hex"], 16)
            origin = 1 + isqrt(4*n-1)
            # Select every stride and the best allocation exclusively from n.
            all_plans = {arm: plans(n, origin, *arm) for arm in ARMS}
            selected = min(ARMS[-4:], key=lambda a: (all_plans[a][1].total, ARMS.index(a)))
            p, s = int(row["p_hex"], 16), int(row["q_hex"], 16)
            z = p+s-origin
            assert p*s == n and p != s and z == int(row["target_offset"])
            assert n.bit_length() == int(row["bits"]) and 0 <= z
            for (extra, q), choices in all_plans.items():
                for index, (policy, plan) in enumerate(zip(("balanced","exact"), choices)):
                    until = stopped(plan, z, q)
                    if args.cases:
                        output.writerow([row[k] for k in ("seed","id","bits","panel")]
                                        + [policy, extra, q, plan.stride, plan.babies,
                                           plan.giants, plan.negative, until, z, int(z<WINDOW)])
                    keys = [(row["panel"], policy, extra, q)]
                    if index == 1 and (extra, q) == selected:
                        keys.append((row["panel"], "selected", 0, 0))
                    for key in keys:
                        values = (1, z<WINDOW, plan.babies, plan.giants, plan.negative, until,
                                  plan.total, plan.babies+until, plan.stride)
                        counts = sums_by_arm[key]
                        for i, value in enumerate(values):
                            counts[i] += value
    if not args.cases:
        output.writerow("panel policy baby_extra giant_q inputs hits babies_sum giants_full_sum giants_negative_sum giants_stop_sum total_full_sum total_stop_sum stride_sum".split())
        for key, value in sorted(sums_by_arm.items()):
            output.writerow((*key, *value))


if __name__ == "__main__":
    main()
