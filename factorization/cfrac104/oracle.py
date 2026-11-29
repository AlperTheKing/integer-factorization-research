"""Exact, untimed reach of signed CFRAC relations on certified synthetic semiprimes."""
import argparse
import csv
import sys
from dataclasses import dataclass
from math import gcd, isqrt, prod
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lp104"))
from graph import certified_residuals


PRIMES = tuple(p for p in range(2, 252) if all(p % d for d in range(2, isqrt(p)+1)))
CANDIDATES = (1, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31)
PENALTY = (0, 141, 206, 249, 307, 328, 363, 377, 401, 431, 440)
SPLIT = (281, 206, 166, 123, 109, 91, 84, 73, 62, 59)
RAMIFIED = (94, 82, 71, 56, 51, 43, 40, 35, 30, 28)
POLICIES = ((127, 256, (0,)), (127, 2048, (0, 1, 2)), (251, 8192, (0, 1, 2)))


def choose(n):
    def score(k):
        d = k*n
        value = {1: 355, 5: 177}.get(d % 8, 89) - PENALTY[CANDIDATES.index(k)]
        for p, split, ram in zip(CANDIDATES[1:], SPLIT, RAMIFIED, strict=True):
            if d % p == 0:
                value += ram
            elif pow(d, (p-1)//2, p) == 1:
                value += split
        return value
    return sorted(CANDIDATES, key=lambda k: (-score(k), k))[:2]


def stream(n, k, length):
    """Use textbook complete quotients and convergent numerators modulo n."""
    d = k*n
    root = isqrt(d)
    if root*root == d:
        raise ValueError("square radicand")
    a, b, c = root, 0, 1
    x0, x1 = 0, 1
    sign = -1
    for _ in range(length):
        x0, x1 = x1, (a*x1+x0) % n
        b = a*c-b
        c, rem = divmod(d-b*b, c)
        v = sign*c
        if rem or (x1*x1-v) % n or gcd(x1, n) != 1:
            raise ArithmeticError("invalid or non-invertible square-congruence row")
        yield x1, v
        a = (root+b)//c
        sign = -sign


@dataclass
class Row:
    stream: int
    index: int
    x: int
    v: int
    rest: int
    parity: tuple


def smooth(row, source, i, bound):
    x, v = row
    rest = abs(v)
    columns = [-1] if v < 0 else []
    for p in PRIMES:
        if p > bound or rest == 1:
            break
        if rest % p == 0:
            parity = 0
            while rest % p == 0:
                rest //= p
                parity ^= 1
            if parity:
                columns.append(p)
    return Row(source, i, x, v, rest, tuple(columns))


class Kernel:
    """Keep every eligible row, with an independent prime (or sign) column."""
    def __init__(self, n):
        self.n = n
        self.columns = {}
        self.pivots = {}
        self.rows = []
        self.deps = 0

    def insert(self, row, large):
        mask = 0
        for p in (*row.parity, *large):
            j = self.columns.setdefault(p, len(self.columns))
            mask ^= 1 << j
        support = 1 << len(self.rows)
        self.rows.append(row)
        while mask:
            j = mask.bit_length()-1
            if j not in self.pivots:
                self.pivots[j] = mask, support
                return None
            other, why = self.pivots[j]
            mask ^= other
            support ^= why
        self.deps += 1
        entries = []
        while support:
            bit = support & -support
            entries.append(self.rows[bit.bit_length()-1])
            support ^= bit
        v = prod(r.v for r in entries)
        if v < 1:
            raise ArithmeticError("negative dependency")
        y = isqrt(v)
        x = 1
        for r in entries:
            x = x*r.x % self.n
        if v != y*y or (x*x-v) % self.n:
            raise ArithmeticError("dependency did not reconstruct an exact square")
        factors = [gcd(x-y, self.n), gcd(x+y, self.n)]
        if any(1 < f < self.n for f in factors):
            if prod(factors) != self.n:
                raise ArithmeticError("noncomplementary gcds")
            return min(factors), ",".join(f"{r.stream}.{r.index}" for r in reversed(entries))
        return None


def case(n, rows, bound, limit, mode, rest_factors=None):
    kernels = [Kernel(n) for _ in range(2 if mode == 1 else 1)]
    first, witness, factor = 0, "-", 0
    for i in range(limit):
        source = i % 2 if mode else 0
        row = rows[source][i//2 if mode else i]
        if rest_factors is None:
            if row.rest > bound*bound:
                continue
            large = (row.rest,) if row.rest > 1 else ()
        else:
            large = tuple(p for p, e in rest_factors[row.rest] if e % 2)
        current = kernels[source if mode == 1 else 0]
        result = current.insert(row, large)
        if result and not first:
            first = i+1
            factor, witness = result
    return (sum(len(k.rows) for k in kernels), sum(len(k.pivots) for k in kernels),
            sum(k.deps for k in kernels), first, f"{factor:x}", witness)


def audit(rec, helper, expanded_steps, extended):
    n, p, q = (int(rec[name], 16) for name in ("n_hex", "p_hex", "q_hex"))
    if p*q != n or not 31 < p < q or n.bit_length() != int(rec["bits"]):
        raise ValueError("malformed certified balanced input")
    ks = choose(n)
    policies = ((251, 32768, (0, 1, 2)),) if extended else POLICIES
    max_steps = max(max(budget for _, budget, _ in policies), expanded_steps if helper else 0)
    raw = [list(stream(n, k, max_steps if i == 0 else (max_steps+1)//2)) for i, k in enumerate(ks)]
    for bound in sorted({b for b, _, _ in policies}):
        longest = max(steps for b, steps, _ in policies if b == bound)
        full_audit = helper and bound == policies[0][0]
        span = max(longest, expanded_steps if full_audit else 0)
        rows = [[smooth(row, i, j+1, bound) for j, row in enumerate(s[:span if i == 0 else (span+1)//2])]
                for i, s in enumerate(raw)]
        for b, budget, modes in policies:
            if b == bound:
                for mode in modes:
                    yield ("one-large", *ks, b, budget, mode, *case(n,rows,b,budget,mode))
        if full_audit:
            rests = [row.rest for i, s in enumerate(rows)
                     for row in s[:expanded_steps if i == 0 else (expanded_steps+1)//2]]
            factors = certified_residuals(rests, helper)
            for mode in (0, 1, 2):
                yield ("all-factored", *ks, bound, expanded_steps, mode,
                       *case(n,rows,bound,expanded_steps,mode,factors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--factor-helper", type=Path)
    parser.add_argument("--expanded-steps", type=int, default=2048)
    parser.add_argument("--extended", action="store_true", help="replace the native policies by B=251 and 32768 steps in all three modes")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if not 1 <= args.expanded_steps <= 65536:
        parser.error("expanded steps must be in [1,65536]")
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("seed id n_hex bits policy k1 k2 B steps mode rows rank nullity first_split divisor_hex witness".split())
    with args.manifest.open() as f:
        inputs = csv.DictReader(f, delimiter="\t")
        for index, rec in enumerate(inputs):
            if args.limit is not None and index >= args.limit:
                break
            for result in audit(rec, args.factor_helper, args.expanded_steps, args.extended):
                writer.writerow([rec["seed"], rec["id"], rec["n_hex"], rec["bits"], *result])


if __name__ == "__main__":
    main()
