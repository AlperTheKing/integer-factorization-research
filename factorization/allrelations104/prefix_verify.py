"""Check the first productive position by certified CRT signs on each side of that position."""
import argparse
import csv
import sys
from functools import cache
from math import gcd, isqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "subsum104"))
from unrestricted_oracle import elimination, signature

LIMIT = 1 << 20
METHODS = ("opaque", "one", "two", "anchor4", "anchor16", "native_two",
           "retained_anchor4", "retained_anchor16")


def native_positions(trace):
    result = {}
    with trace.open() as source:
        for line in source:
            if line.startswith("I "):
                nhex = line.split()[4]
                pol = 0
            elif line.startswith("P "):
                pol += 1
                fields = tuple(map(int, line.split()[1:]))
                selected, kept = set(), {}
                result[nhex, pol] = (fields, selected, kept)
            elif line.startswith("S "):
                selected.update(map(int, line.split()[1:]))
            elif line.startswith("K "):
                _, index, residual = line.split()
                kept[int(index)] = int(residual)
    return result


@cache
def prime(value):
    if value < 2 or value % 2 == 0:
        return value == 2
    return all(value % j for j in range(3, isqrt(value) + 1, 2))


@cache
def split_primes(n, first):
    found = []
    q = first + 1
    while len(found) < 16:
        if prime(q) and pow(n, (q - 1) // 2, q) == 1:
            found.append(q)
        q += 1
    return found


def small_factors(rhs, residual, base):
    value, remainder = divmod(abs(rhs), residual)
    if remainder:
        raise ValueError("cofactor does not divide the signed relation")
    factors = []
    for ell in base:
        if value == 1:
            break
        e = 0
        while value % ell == 0:
            value //= ell
            e += 1
        if e:
            factors.append((ell, e))
    if value != 1:
        raise ValueError("unaccounted factor")
    return tuple(factors)


def check_boundary(rows, last, character):
    # Equal left sides give the same signed relation on these fixed trajectories.
    # The final productive row must add a genuinely new congruence.
    if last is None or last[0] in rows:
        raise ValueError("claimed stopping position did not add a relation")
    nullity_before, hit_before = elimination(rows, character)
    rows[last[0]] = last[1]
    nullity_at, hit_at = elimination(rows, character)
    if hit_before or not hit_at or nullity_at != nullity_before + 1:
        raise ValueError("CRT rank disagrees with the claimed first productive position")
    return nullity_before, nullity_at


def check(args):
    geometries = native_positions(args.native)
    methods = METHODS[:5] if args.replication else METHODS
    visited = set()
    with args.labels.open() as f:
        labels = {r["n_hex"]: (int(r["p_hex"], 16), int(r["q_hex"], 16))
                  for r in csv.DictReader(f, delimiter="\t")}
    stops = {}
    with args.ledger.open() as f:
        for r in csv.DictReader(f, delimiter="\t"):
            key = r["n_hex"], r["method"]
            if key in stops:
                raise ValueError("duplicate oracle result")
            stops[key] = int(r["first_factor_poly"]), int(r["first_factor_index"])
    used = set()
    with args.trace.open() as stream, args.output.open("w") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("n_hex method first_poly first_index distinct_rows nullity_before nullity_at".split())
        for line in stream:
            label, *v = line.split()
            if label == "I":
                nhex = v[3]
                n = int(nhex, 16)
                p, q = labels[nhex]
                if n != p*q or p >= q:
                    raise ValueError("incorrect label")
                cp, cq = signature(p), signature(q)
                def character(y, negative, factors):
                    return cp(y, negative, factors) ^ cq(y, negative, factors)
                pol = 0
                positions = {m: stops[nhex, m] for m in methods}
                if any(stop[0] < 1 or stop[1] < 0 for stop in positions.values()):
                    raise ValueError("unresolved oracle prefix")
                before = {m: {} for m in methods}
                last = dict.fromkeys(methods)
            elif label == "P":
                pol += 1
                fields = tuple(map(int, v))
                length, disp, a, b, k, ev, pmax, *fb = fields
                native, selected, kept = geometries[nhex, pol]
                if native != fields or (nhex, pol) in visited:
                    raise ValueError("geometries disagree")
                visited.add((nhex, pol))
                if not args.replication and len(selected) != ev:
                    raise ValueError("missing native survivors")
                anchors = split_primes(k*n, max(fb))
                previous = -1
            elif label == "R":
                i, residual, l1, l2 = map(int, v)
                if not previous < i < length:
                    raise ValueError("rows out of lattice order")
                previous = i
                if pol > max(stop[0] for stop in positions.values()):
                    continue
                take = {"opaque": residual == 1 or pmax < residual < LIMIT,
                        "one": l1 == 1, "two": l1 >= 1,
                        "native_two": i in selected and l1 >= 1}
                for m, count in (("anchor4", 4), ("anchor16", 16)):
                    take[m] = l1 == 1 or (l1 > 1 and (l1 in anchors[:count] or l2 in anchors[:count]))
                    accepted = kept.get(i)
                    if accepted is not None and (accepted != residual or l1 != 1):
                        raise ValueError("native cofactor is outside the full and prime cases")
                    take["retained_" + m] = accepted is not None or (
                        l1 >= 1 and (l1 in anchors[:count] or l2 in anchors[:count]))
                relevant = [m for m in methods if take[m] and (pol, i) <= positions[m]]
                if not relevant:
                    continue
                if (l1, l2) != (0, 0):
                    if l1*l2 != residual or not 1 <= l1 <= l2 < LIMIT or any(
                            not prime(ell) for ell in (l1, l2) if ell > 1):
                        raise ValueError("wrong prime labels")
                y = abs(a*(i-disp) + b)
                rhs = y*y - k*n
                if gcd(y, n) != 1:
                    raise ValueError("nonunit needs independent direct gcd handling")
                small = small_factors(rhs, residual, fb)
                for m in relevant:
                    if m == "opaque":
                        extras = ((residual, 1),) if residual != 1 else ()
                    elif l1 == l2 and l1 > 1:
                        extras = ((l1, 2),)
                    else:
                        extras = tuple((ell, 1) for ell in (l1, l2) if ell > 1)
                    relation = rhs < 0, tuple(sorted(small + extras))
                    if positions[m] == (pol, i):
                        last[m] = y, relation
                    elif before[m].setdefault(y, relation) != relation:
                        raise ValueError("inconsistent duplicate square root")
            elif label == "Z":
                for m in methods:
                    nullities = check_boundary(before[m], last[m], character)
                    wr.writerow([nhex, m, *positions[m], len(before[m]), *nullities])
                    used.add((nhex, m))
            elif label != "C":
                raise ValueError("unexpected record")
        if visited != set(geometries) or used != set(stops):
            raise ValueError("incomplete verification")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("labels", "trace", "native", "ledger", "output"):
        ap.add_argument(name, type=Path)
    ap.add_argument("--replication", action="store_true", help="check the five score-independent policies")
    check(ap.parse_args())
