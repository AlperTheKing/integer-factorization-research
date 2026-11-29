"""Exact offline replay of signed survivor relations in pinned scalar Kleinjung MPQS.

The five policies use identical scanned positions and restart on native attempt
boundaries. The last policy admits the complete factorization of every distinct
survivor. Certified input factors enter only the independent character check.
"""
import argparse
import csv
import gzip
from collections import Counter
from dataclasses import dataclass, field
from math import gcd, isqrt, prod
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "subsum104"))
from unrestricted_oracle import signature
from graph_cycle import CycleGraph

POLICIES = ("stock", "split-stock", "one", "two", "unrestricted")
LP_LIMIT = 1 << 20


def require(test, message):
    if not test:
        raise ValueError(message)


def certified_residuals(values, helper):
    values = sorted(set(values) - {1})
    result = {1: ()}
    if not values:
        return result
    raw = subprocess.run([str(helper.resolve())], input="".join(f"{r}\n" for r in values),
                         capture_output=True, text=True, check=True)
    for line in raw.stdout.splitlines():
        r, *entries = map(int, line.split())
        factors = tuple(zip(entries[::2], entries[1::2], strict=True))
        require(r not in result and len(dict(factors)) == len(factors), "repeated residual or prime")
        require(all(p >= 2 and e > 0 for p, e in factors) and prod(p**e for p, e in factors) == r,
                "residual factorization does not reconstruct")
        result[r] = factors
    require(set(result) == set(values) | {1}, "incomplete residual table")
    return result


@dataclass
class Row:
    poly: int
    survivors: int
    y: int
    value: int
    accepted: bool
    base: tuple
    rest: int


@dataclass
class Attempt:
    rows: list = field(default_factory=list)
    solves: dict = field(default_factory=dict)
    polynomials: int = 0
    survivors: int = 0


def trace_cases(src):
    """Yield one finite trace at a time; survivor indices within polynomials are implicit."""
    n = 0
    attempt = None
    for line in src:
        if not line.strip() or line.startswith("#"):
            continue
        event, *fields = line.split()
        if event == "I":
            require(n == 0, "nested trace")
            n, attempts = int(fields[0], 16), []
        elif event == "B":
            require(n > 0 and attempt is None and int(fields[0]) == len(attempts)+1, "attempt sequence")
            attempt, base = Attempt(), ()
        elif event == "F":
            require(attempt is not None and not base and not attempt.rows, "invalid factor-base event")
            base = tuple(map(int, fields[0].split(",")))
            require(2 in base and min(base) >= 2 and len(set(base)) == len(base), "invalid base")
        elif event == "P":
            poly, survivors = map(int, fields)
            require(base and poly == attempt.polynomials + 1 and survivors >= 0, "invalid polynomial")
            require(len(attempt.rows) == attempt.survivors, "missing previous polynomial survivors")
            attempt.polynomials = poly
            attempt.survivors += survivors
        elif event == "R":
            y, v, accepted = int(fields[0], 16), int(fields[1]), int(fields[2])
            require(attempt and len(attempt.rows) < attempt.survivors and v and accepted in (0, 1),
                    "invalid survivor")
            require((y*y-v) % n == 0, "invalid square congruence")
            if v < 0:
                factors = [(-1, 1)]
            else:
                factors = []
            rest = abs(v)
            for p in base:
                if rest % p == 0:
                    exp = 0
                    while rest % p == 0:
                        rest //= p
                        exp += 1
                    factors.append((p, exp))
            attempt.rows.append(Row(attempt.polynomials, attempt.survivors, y, v, bool(accepted),
                                    tuple(factors), rest))
        elif event == "G":
            require(attempt and len(attempt.rows) == attempt.survivors, "unaligned stock solve")
            attempt.solves.setdefault(attempt.polynomials, []).append(tuple(map(int, fields)))
        elif event == "E":
            require(attempt and int(fields[0]) == len(attempts)+1 and
                    len(attempt.rows) == attempt.survivors, "unfinished attempt")
            attempts.append(attempt)
            attempt = None
        elif event == "Z":
            require(n and attempts and attempt is None, "invalid end of trace")
            yield n, attempts
            n = 0
        else:
            raise ValueError(f"unknown event {event}")
    require(n == 0 and attempt is None, "truncated trace")


class Kernel:
    def __init__(self):
        self.basis = {}
        self.columns = {}
        self.origins = []
        self.seen = set()
        self.atoms = set()
        self.nullity = 0
        self.productive = False

    def insert(self, row, factors, char, n):
        """Store an echelon basis with provenance plus an independent Fp/Fq character."""
        mask = 0
        for prime, exp in factors:
            if exp & 1:
                key = self.columns.setdefault(prime, len(self.columns))
                mask |= 1 << key
        witness = 1 << len(self.origins)
        self.origins.append(row)
        while mask:
            top = mask.bit_length() - 1
            if top not in self.basis:
                self.basis[top] = mask, witness, char
                return None
            other, support, other_char = self.basis[top]
            mask ^= other
            witness ^= support
            char ^= other_char
        self.nullity += 1
        x, rhs = 1, 1
        while witness:
            low = witness & -witness
            member = self.origins[low.bit_length()-1]
            x = x * member.y % n
            rhs *= member.value
            witness -= low
        require(rhs > 0, "dependency has negative sign")
        y = isqrt(rhs)
        require(y*y == rhs and (x*x-rhs) % n == 0, "dependency failed exact square reconstruction")
        divisors = [g for g in (gcd(x-y, n), gcd(x+y, n)) if 1 < g < n]
        require(bool(divisors) == bool(char), "field sign character disagrees with both exact gcds")
        self.productive |= bool(divisors)
        return min(divisors, default=0)


def replay(n, p, q, attempts, helper):
    require(p*q == n and p != q and min(p, q) > 2, "invalid input certificate")
    plus, minus = signature(p), signature(q)
    tables = certified_residuals((r.rest for a in attempts for r in a.rows), helper)
    counts = {k: Counter() for k in POLICIES}
    poly_offset = survivors_offset = native_solves = 0
    for attempt in attempts:
        live = {k: Kernel() for k in POLICIES}
        graph = CycleGraph()
        seen = {}
        indexed = [[] for _ in range(attempt.polynomials + 1)]
        for row in attempt.rows:
            indexed[row.poly].append(row)
        for poly, rows in enumerate(indexed):
            for row in rows:
                if row.y in seen:
                    require(seen[row.y] == row.value, "same source changes signed value within an attempt")
                    if row.accepted:
                        require(row.y not in live["stock"].seen, "stock stored a source twice")
                    else:
                        continue
                seen[row.y] = row.value
                require(gcd(row.y, n) == 1, "nonunit survivor needs a direct-factor audit")
                large = tables[row.rest]
                opaque = row.base + ((("r", row.rest), 1),) if row.rest > 1 else row.base
                exact = row.base + large
                signed = row.value < 0
                unsigned = [(a, e) for a, e in exact if a != -1]
                char = plus(row.y, signed, unsigned) ^ minus(row.y, signed, unsigned)
                # Using an opaque composite changes an individual signature by
                # a column-linear term. For exact agreement with the native
                # kernel use the character of the opaque labels themselves.
                stock_unsigned = [(a, e) for a, e in row.base if a != -1]
                if row.rest > 1:
                    stock_unsigned.append((row.rest, 1))
                stock_char = (plus(row.y, signed, stock_unsigned) ^ minus(row.y, signed, stock_unsigned)
                              if row.accepted else 0)
                omega = sum(e for _, e in large)
                within = all(a < LP_LIMIT for a, _ in large)
                for k in POLICIES:
                    keep = (row.accepted or k == "unrestricted" or
                            (k == "one" and within and omega <= 1) or
                            (k == "two" and within and omega <= 2))
                    h, c = live[k], counts[k]
                    if not keep or row.y in h.seen:
                        continue
                    h.seen.add(row.y)
                    c["kept"] += 1
                    if k == "two":
                        graph.add(row.base, large, char)
                    c["full" if not omega else "one_lp" if omega == 1 else
                      "two_lp" if omega == 2 else "more_lp"] += 1
                    if row.accepted and k == "stock" and row.rest > 1:
                        h.atoms.add(row.rest)
                    d = h.insert(row, opaque if k == "stock" else exact,
                                 stock_char if k == "stock" else char, n)
                    if d is None:
                        continue
                    c["dependencies"] += 1
                    if not c["first_dep_poly"]:
                        c["first_dep_poly"] = poly_offset + poly
                        c["first_dep_surv"] = survivors_offset + row.survivors
                    if d and not c["first_split_poly"]:
                        require(n % d == 0 and d in (p,q), "bad divisor")
                        c["first_split_poly"] = poly_offset + poly
                        c["first_split_surv"] = survivors_offset + row.survivors
                        c["divisor"] = d
            require((graph.nullity, graph.productive) == (live["two"].nullity, live["two"].productive),
                    "spanning-forest projection disagrees with direct elimination")
            for nullity, columns in attempt.solves.get(poly, []):
                h = live["stock"]
                require((nullity, columns) == (h.nullity, len(h.origins)-len(h.atoms)),
                        f"native elimination mismatch n={n:x} poly={poly}: {(nullity, columns)} "
                        f"vs {(h.nullity, len(h.origins)-len(h.atoms))}")
                native_solves += 1
        poly_offset += attempt.polynomials
        survivors_offset += attempt.survivors
    for i, k in enumerate(POLICIES):
        c = counts[k]
        require(0 < c["first_dep_poly"] <= c["first_split_poly"] <= poly_offset, "incomplete factorization")
        if i:
            prev = counts[POLICIES[i-1]]
            require(c["first_dep_poly"] <= prev["first_dep_poly"] and
                    c["first_split_poly"] <= prev["first_split_poly"], "non-monotone extension")
        yield [k, len(attempts), native_solves, poly_offset, survivors_offset,
               *[c[key] for key in ("kept", "dependencies", "first_dep_poly", "first_dep_surv",
                                     "first_split_poly", "first_split_surv")], f'{c["divisor"]:x}',
               *[c[key] for key in ("full", "one_lp", "two_lp", "more_lp")]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("trace", type=Path)
    parser.add_argument("factor_helper", type=Path)
    parser.add_argument("--prefix", type=int, help="verify a trace restricted to the first N manifest rows")
    args = parser.parse_args()
    with args.manifest.open() as fh:
        manifest = list(csv.DictReader((l for l in fh if not l.startswith("#")), delimiter="\t"))
    if args.prefix is not None:
        manifest = manifest[:args.prefix]
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("seed input_id n_hex bits policy attempts native_solves polynomials survivors kept "
                    "dependencies first_dep_poly first_dep_surv first_split_poly first_split_surv "
                    "divisor_hex full one_lp two_lp more_lp".split())
    opener = gzip.open if args.trace.suffix == ".gz" else open
    with opener(args.trace, "rt") as src:
        for rec, (n, attempts) in zip(manifest, trace_cases(src), strict=True):
            require(n == int(rec["n_hex"], 16) and n.bit_length() == int(rec["bits"]), "manifest differs")
            for row in replay(n, int(rec["p_hex"], 16), int(rec["q_hex"], 16), attempts, args.factor_helper):
                writer.writerow([rec["seed"], rec.get("input_id", rec.get("id")), rec["n_hex"], rec["bits"], *row])


if __name__ == "__main__":
    main()
