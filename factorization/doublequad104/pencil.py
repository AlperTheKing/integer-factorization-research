"""Exact finite two-quadratic NFS pencil diagnostic, using only public moduli."""
import argparse
from contextlib import ExitStack
import csv
from itertools import combinations
from math import gcd, isqrt, log2
from pathlib import Path

STRIDES = (1, 6, 30)
BOUNDS = (127, 251)
POLICIES = ("rational", "numerator")
POINTS = tuple((a, b) for b in range(1, 25) for a in range(-32, 33) if gcd(a, b) == 1)
PRIMES = tuple(p for p in range(2, max(BOUNDS) + 1) if all(p % j for j in range(2, isqrt(p) + 1)))


def inner(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def cross(x, y):
    return tuple(x[(j+1)%3] * y[(j+2)%3] - x[(j+2)%3] * y[(j+1)%3] for j in range(3))


def basis(n):
    m = isqrt(n)
    if (2*m+1)**2 < 4*n:
        m += 1
    u, v = (-m, 1, 0), (n-m*m, 0, 1)
    while True:
        if inner(u, u) > inner(v, v):
            u, v = v, u
        norm, dot = inner(u, u), inner(u, v)
        if 2*abs(dot) <= norm:
            break
        q = (2*abs(dot) + norm) // (2*norm)
        if dot < 0:
            q = -q
        v = tuple(b-q*a for a, b in zip(u, v, strict=True))
    def orient(z):
        return z if next(a for a in reversed(z) if a) > 0 else tuple(-a for a in z)
    u, v = orient(u), orient(v)
    target = (1, m, m*m-n)
    w = cross(u, v)
    assert w == target or w == tuple(-z for z in target)
    assert w[1]**2-w[0]*w[2] == n
    return m, u, v


def leading_factors(x):
    """Factor the input-dependent leading coefficient once per polynomial."""
    x = abs(x)
    out = {}
    p = 2
    while p*p <= x:
        while x % p == 0:
            out[p] = out.get(p, 0) + 1
            x //= p
        p = 3 if p == 2 else p + 2
    if x > 1:
        out[x] = 1
    return out


def smooth_parity(x, bound):
    """Return parity of prime factors for a positive B-smooth integer."""
    parity = set()
    for p in PRIMES:
        if p > bound or p*p > x:
            break
        while x % p == 0:
            parity.symmetric_difference_update((p,))
            x //= p
    if x > bound:
        return None
    if x > 1:
        parity.symmetric_difference_update((x,))
    return parity


def memberships(F, A, afactors, bound):
    """Parity of F/A, including the sign and any fixed denominator primes."""
    common = gcd(F, A)
    num, den = abs(F)//common, abs(A)//common
    top = smooth_parity(num, bound)
    if top is None:
        return {}
    bottom = {p for p, e in afactors.items() if e % 2}
    # In square classes F/A = F*A; after reducing first, restore den directly.
    den_parity = set()
    large_den = False
    for p in afactors:
        while den % p == 0:
            den //= p
            den_parity.symmetric_difference_update((p,))
            large_den |= p > bound
    assert den == 1
    parity = top ^ den_parity
    if (F < 0) != (A < 0):
        parity.add(-1)
    accepted = {}
    if not large_den:
        accepted["rational"] = parity
    f_parity = smooth_parity(abs(F), bound)
    if f_parity is not None:
        assert (parity - {-1}) == (f_parity ^ bottom)
        accepted["numerator"] = parity
    return accepted


class Kernel:
    def __init__(self):
        self.indices = {}
        self.basis = {}
        self.deps = []
        self.count = 0

    def insert(self, left, lcols, right, rcols):
        mask = 0
        for side, cols in ((left, lcols), (right, rcols)):
            for col in sorted(cols):
                key = side, col
                position = self.indices.setdefault(key, len(self.indices))
                mask ^= 1 << position
        why = 1 << self.count
        self.count += 1
        while mask:
            j = mask.bit_length()-1
            if j not in self.basis:
                self.basis[j] = mask, why
                return
            stored, history = self.basis[j]
            mask ^= stored
            why ^= history
        self.deps.append(why)


def support(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length()-1
        mask ^= bit


def add_table(stack, directory, name, cols):
    dest = stack.enter_context((directory/f"pencil-{name}.tsv").open("w"))
    writer = csv.writer(dest, delimiter="\t", lineterminator="\n")
    writer.writerow(cols.split())
    return writer.writerow


def analyze(case, n, m, f, g, stride, writers):
    field_table, edge_table, dep_table, summary, special = writers
    fields = {}
    for side, t, raw in [("g", "", g)] + [
        (f"t{j}", j*stride, tuple(x + j*stride*y for x,y in zip(f,g,strict=True))) for j in range(-3,4)]:
        C,B,A = raw
        disc = B*B - 4*A*C
        status = "ok"
        if A == 0:
            status = "linear"
        elif disc >= 0 and isqrt(disc)**2 == disc:
            status = "reducible"
        d = gcd(2*A, n)
        if 1 < d < n:
            special([case,n,stride,side,"leading",d,"",""])
            status = "leading-factor"
        elif d == n and A != 0:
            status = "nonunit-leading"
        ramified = gcd(disc, n)
        if 1 < ramified < n:
            special([case,n,stride,side,"discriminant",ramified,"",""])
            status = "discriminant-factor"
        elif ramified == n:
            status = "nonunit-discriminant"
        assert (A*m*m+B*m+C) % n == 0 and gcd(A,gcd(B,C)) == 1
        field_table([case,n,m,stride,side,t,A,B,C,disc,status])
        if status == "ok":
            fields[side] = (A,B,C,leading_factors(A))
    for left,right in combinations(fields,2):
        w = cross(fields[left][2::-1], fields[right][2::-1])
        if "g" in (left,right):
            delta = 1
        else:
            delta = stride*(int(left[1:])-int(right[1:]))
        assert w[1]**2-w[0]*w[2] == delta*delta*n
        d = gcd(delta,n)
        if 1 < d < n:
            special([case,n,stride,f"{left}/{right}","slope-difference",d,"",""])
    for bound in BOUNDS:
        buckets = {p: (Kernel(), Kernel(), [0]*9) for p in POLICIES}
        log_F = log_A = 0.0
        tested = 0
        for a,b in POINTS:
            d = gcd(a-b*m,n)
            if d != 1:
                if 1 < d < n:
                    special([case,n,stride,"", "point",d,a,b])
                continue
            good = {policy:{} for policy in POLICIES}
            for side,(A,B,C,afactors) in fields.items():
                F = A*a*a + B*a*b + C*b*b
                d = gcd(F,n)
                if d != 1:
                    if 1 < d < n:
                        special([case,n,stride,side,"norm",d,a,b])
                    continue
                tested += 1
                log_F += log2(abs(F))
                log_A += log2(abs(A))
                for policy, cols in memberships(F,A,afactors,bound).items():
                    good[policy][side] = cols
            for policy, points in good.items():
                mat, pair, hist = buckets[policy]
                names = list(points)
                hist[len(names)] += 1
                if "g" in points and "t0" in points:
                    pair.insert("g", points["g"], "t0", points["t0"])
                for right in names[1:]:
                    left = names[0]
                    edge_table([case,stride,bound,policy,mat.count,a,b,left,right])
                    mat.insert(left,points[left],right,points[right])
        for policy,(mat,pair,hist) in buckets.items():
            for i,mask in enumerate(mat.deps):
                dep_table([case,stride,bound,policy,i,",".join(map(str,support(mask)))])
            assert len(mat.deps) + len(mat.basis) == mat.count
            assert sum(max(0,k-1)*v for k,v in enumerate(hist)) == mat.count
            summary([case,n,stride,bound,policy,len(fields),len(POINTS),tested,
                     max((max(abs(x) for x in z[:3]) for z in fields.values()),default=0),
                     f"{log_F/tested:.6f}" if tested else "",
                     f"{log_A/tested:.6f}" if tested else "",
                     f"{(log_F-log_A)/tested:.6f}" if tested else "",*hist, sum(hist[2:]),mat.count,len(mat.basis),
                     len(mat.deps),pair.count,len(pair.basis),len(pair.deps)])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("public_manifest",type=Path)
    ap.add_argument("output_dir",type=Path)
    args = ap.parse_args()
    with args.public_manifest.open() as f:
        inputs = [int(r["n_hex"],16) for r in csv.DictReader(f,delimiter="\t")][:12]
    if len(inputs) != 12 or len(set(inputs)) != 12:
        raise ValueError("expected 12 distinct numbers")
    with ExitStack() as st:
        names = (
            ("fields","case n m stride side t A B C discriminant status"),
            ("edges","case stride B policy edge a b left right"),
            ("kernels","case stride B policy dependency edges"),
            ("summary","case n stride B policy fields primitive_points field_point_tests max_coefficient mean_log2_abs_F mean_log2_abs_A mean_log2_abs_norm h0 h1 h2 h3 h4 h5 h6 h7 h8 multi_points star_rows star_rank star_nullity pair_rows pair_rank pair_nullity"),
            ("factors","case n stride side source factor a b"))
        writers = [add_table(st,args.output_dir,name,cols) for name,cols in names]
        for case,n in enumerate(inputs):
            m,f,g = basis(n)
            d = gcd(m,n)
            if 1 < d < n:
                writers[-1]([case,n,"","","modular-root",d,"",""])
                continue
            for stride in STRIDES:
                analyze(case,n,m,f,g,stride,writers)


if __name__ == "__main__":
    main()
