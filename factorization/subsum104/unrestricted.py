"""Exact offline square-congruence diagnostic for factor-complete native SSS traces.

For unit sources y, any binary dependency c of the signed exponent rows gives
X = product(y), V = product(y²-n) = Y² > 0. The class X/Y mod n in
{square roots of 1}/{±1} is multiplicative under XOR: deleting a common row
changes the ratio by y²/|y²-n| = ±1 modulo n. For distinct odd primes n=pq the
quotient has order two. Thus a productive dependency exists iff some basis
vector gives a proper gcd. Exactly half the kernel is productive in that case.
Identical |y| rows add only a globally trivial dependency, including opposite
source signs. A nonunit source is checked for a direct factor separately.

Parities include every prime, even one above the usual large-prime bound.
"""

import argparse
import csv
import itertools
import math
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from dataclasses import dataclass
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portfolio104"))
from analyze import read_results


def require(ok, message):
    if not ok:
        raise ValueError(message)


def extract(n, sources):
    left, value = 1, 1
    for y in sources:
        left = left * y % n
        value *= y*y - n
    require(value > 0, "dependency has nonpositive product")
    right = math.isqrt(value)
    require(right*right == value and (left*left-value) % n == 0, "dependency is not a square")
    for x in (left-right, left+right):
        d = math.gcd(x, n)
        if 1 < d < n:
            return d
    return 0


@dataclass
class Audit:
    direct: int = 0
    columns: int = 0
    rank: int = 0
    nullity: int = 0
    productive_basis: int = 0
    divisor: int = 0


def extract_from_powers(n, sources, rows):
    # The signed integer product is a square iff all valuations and the
    # number of negative terms are even. Rebuild its positive root modulo n.
    left, right, negative = 1, 1, 0
    powers = Counter()
    for y in sources:
        left = left * y % n
        sign, factors = rows[y]
        negative += sign
        for p, e in factors:
            powers[p] += e
    require(negative % 2 == 0, "dependency has negative product")
    for p, e in powers.items():
        require(e % 2 == 0, "dependency has a nonsquare prime-power product")
        right = right * pow(p, e//2, n) % n
    require((left*left-right*right) % n == 0, "reconstructed witness fails congruence")
    for x in (left-right, left+right):
        d = math.gcd(x, n)
        if 1 < d < n:
            return d
    return 0


def witness_audit(n, rows, compact=False):
    units = []
    primes = set()
    signs = False
    audit = Audit()
    for y, (negative, factors) in rows.items():
        g = math.gcd(y, n)
        if g != 1:
            if g == n:
                g = next((p for p, _ in factors if 1 < p < n and n % p == 0), 0)
            require(1 < g < n and n % g == 0, "nonunit did not expose a factor of the semiprime")
            audit.direct += 1
            audit.divisor = audit.divisor or g
            continue
        odds = [p for p, e in factors if e % 2]
        units.append((y, negative, odds))
        primes.update(odds)
        signs |= bool(negative)
    # Lower-index columns hold smaller primes. Rare large factors pivot first.
    audit.columns = len(primes) + int(signs)
    total_units = len(units)
    if compact:
        # Every removed row has a private odd prime and is independent of
        # all other remaining rows. Here successive sweeps use only primes.
        while units:
            frequency = Counter(p for _, _, odds in units for p in odds)
            smaller = [row for row in units if all(frequency[p] > 1 for p in row[2])]
            if len(smaller) == len(units):
                break
            units = smaller
        primes = {p for _, _, odds in units for p in odds}
    columns = {p: i for i, p in enumerate(sorted(primes), 1)}
    pivots = {}
    for i, (_, neg, odds) in enumerate(units):
        a = neg
        for p in odds:
            a |= 1 << columns[p]
        witness = 1 << i
        while a:
            top = a.bit_length()
            if top not in pivots:
                pivots[top] = (a, witness)
                break
            pivot, pivot_witness = pivots[top]
            a ^= pivot
            witness ^= pivot_witness
        else:
            audit.nullity += 1
            # Each such witness has a unique latest source i and is independent.
            def selected(mask):
                while mask:
                    bit = mask & -mask
                    yield units[bit.bit_length()-1][0]
                    mask -= bit
            d = extract_from_powers(n, selected(witness), rows) if compact else extract(n, selected(witness))
            if d:
                audit.productive_basis += 1
                audit.divisor = audit.divisor or d
    audit.rank = len(pivots) + total_units-len(units)
    require(audit.rank + audit.nullity == total_units, "unit row rank-nullity mismatch")
    return audit


def tiny_factors(v):
    factors = []
    p = 2
    while p*p <= v:
        e = 0
        while v % p == 0:
            e += 1
            v //= p
        if e:
            factors.append((p, e))
        p += 1
    if v > 1:
        factors.append((v, 1))
    return tuple(factors)


def self_test():
    # Independently enumerate all subsets without looking at their exponent vectors.
    n = 77
    fixtures = [[5, 8], [39], [9, 39], [0, 7, 11],
                [2, 3, 5, 6, 8, 9, 13, 16, 25, 39],
                [y for y in range(4, 18)]]
    witnessed = set()
    for ys in fixtures:
        rows = {abs(y): (int(y*y < n), tiny_factors(abs(y*y-n))) for y in ys}
        a = witness_audit(n, rows)
        b = witness_audit(n, rows, compact=True)
        require((a.rank,a.nullity,bool(a.divisor)) == (b.rank,b.nullity,bool(b.divisor)),
                "compacted witness basis mismatch")
        units = [y for y in rows if math.gcd(y, n) == 1]
        deps = useful = 0
        for size in range(len(units)+1):
            for sub in itertools.combinations(units, size):
                product = math.prod(y*y-n for y in sub)
                if product < 0:
                    continue
                right = math.isqrt(product)
                if right*right != product:
                    continue
                deps += 1
                left = math.prod(sub)
                useful += any(1 < math.gcd(left+s*right, n) < n for s in (-1, 1))
        require(deps == 1 << a.nullity and useful == (deps//2 if a.productive_basis else 0),
                "exhaustive subset test disagrees with basis")
        require(bool(a.divisor) == bool(useful or len(units) != len(rows)), "nonunit extraction failed")
        witnessed.add((bool(useful), bool(a.direct)))
    require({(False, False), (True, False), (False, True)} <= witnessed, "insufficient toy tests")


def cases_from(timing):
    _, groups, _ = read_results(timing)
    with timing.open() as f:
        rows = csv.DictReader((line for line in f if not line.startswith("#")), delimiter="\t")
        ids = sorted((int(r["seed"]), int(r["input_id"]), int(r["n_hex"], 16)) for r in rows
                     if r["panel"] == "two-prime" and r["method_id"] == "0")
    require(len(ids) == 96 and [n for _, _, n in ids] == [c.n for c in groups["two-prime"]],
            "expected 96 verified two-prime inputs")
    return ids


def certify_cases(ids, gp):
    # Independent oracle inputs. The native search never receives p or q.
    commands = "".join(
        f"F=factorint({n});p=F[1,1];q=F[2,1];print(p,\" \",q,\" \",isprime(p)*isprime(q))\n"
        for _, _, n in ids)
    done = subprocess.run([gp, "-qf"], input=commands, capture_output=True, text=True, check=True)
    result = {}
    for (_, _, n), line in zip(ids, done.stdout.splitlines(), strict=True):
        p, q, valid = map(int, line.split())
        require(valid == 1 and 2 < p < q and p*q == n and p.bit_length() == n.bit_length()//2,
                f"independent semiprime certification failed for {n:x}")
        result[n] = (p, q)
    return result


def save_row(n, tokens, rows):
    y, neg = int(tokens[2], 16), int(tokens[3])
    require(y >= 0 and neg in (0, 1), "invalid relation sign/source")
    factors = []
    product = -1 if neg else 1
    for item in tokens[4:]:
        base, exp = item.split("^")
        p, e = int(base, 16), int(exp)
        require(p >= 2 and 0 < e <= 2*n.bit_length(), "invalid prime power")
        factors.append((p, e))
        product *= p**e
    factors.sort()
    require(all(p != r for (p,_),(r,_) in zip(factors,factors[1:])), "repeated prime label")
    require(product == y*y-n, "factorization does not reconstruct signed relation")
    value = (neg, tuple(factors))
    require(rows.setdefault(y, value) == value, "repeated source has inconsistent factorization")


FIELDS = ("seed", "input_id", "n_hex", "p_hex", "q_hex", "mode", "draws", "progressions",
          "candidate_occurrences", "unique_abs_sources", "direct_nonunits", "unit_odd_columns",
          "unit_rank", "unit_nullity", "productive_basis_vectors", "divisor_hex")


def checked_rank(n, p, q, rows, classify, compact=False):
    audit = witness_audit(n, rows, compact)
    units = {y: r for y, r in rows.items() if y % p and y % q} if audit.direct else rows
    nullity, productive = classify(n, p, q, units)
    require((audit.nullity, bool(audit.productive_basis)) == (nullity, productive)
            and audit.direct == len(rows)-len(units), f"independent classifier mismatch for {n:x}")
    require(not audit.divisor or audit.divisor in (p, q), "invalid reconstructed divisor")
    return (audit.direct, audit.columns, audit.rank, audit.nullity, audit.productive_basis,
            f"{audit.divisor:x}")


def traces(exe, mode, draws, ids):
    with subprocess.Popen([str(exe.resolve()), str(mode), str(draws)], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as child:
        try:
            child.stdin.write("".join(f"{n:x}\n" for _, _, n in ids))
            child.stdin.close()
            for seed, idx, n in ids:
                require(child.stdout.readline().split() == ["N", f"{n:x}"], "trace header identity mismatch")
                rows = {}
                occurrences = 0
                last_draw = 0
                reported_one = False
                def snapshot(limit):
                    return (seed, idx, n, limit, occurrences, rows.copy() if limit < draws else rows)
                for line in child.stdout:
                    tokens = line.split()
                    if tokens[:1] == ["E"]:
                        require(list(map(int,tokens[1:])) == [draws, 16*draws, occurrences],
                                "native draw, progression, or candidate total mismatch")
                        if mode == 3:
                            require(occurrences == 16*draws*513, "unexpected exhaustive count")
                        if draws > 1 and not reported_one:
                            yield snapshot(1)
                        yield snapshot(draws)
                        break
                    require(tokens[:1] == ["R"] and len(tokens) >= 4, "malformed candidate record")
                    draw = int(tokens[1])
                    require(max(1, last_draw) <= draw <= draws, "out-of-order draw")
                    if draw > 1 and not reported_one:
                        yield snapshot(1)
                        reported_one = True
                    save_row(n, tokens, rows)
                    occurrences += 1
                    last_draw = draw
                else:
                    raise ValueError("truncated native trace")
            require(not child.stdout.read(), "unregistered trailing records")
            require(child.wait() == 0, "native emitter failed")
        finally:
            if child.poll() is None:
                child.kill()


SCHEDULE = ((0, 8), (1, 8), (2, 1), (3, 1))
UNIONS = {
    "original1+centered1+strip1+complete1": ((0,1), (1,1), (2,1), (3,1)),
    "original8+centered8+complete1": ((0,8), (1,8), (3,1)),
}
UNION_FIELDS = FIELDS[:5] + ("union", "candidate_occurrences", "sum_component_unique",
                             "unique_abs_sources", "cross_component_repeats") + FIELDS[10:]


def scan(exe, mode, draws, ids, pq, classify):
    for seed, idx, n, limit, occurrences, rows in traces(exe, mode, draws, ids):
        p, q = pq[n]
        yield (seed, idx, f"{n:x}", f"{p:x}", f"{q:x}", mode, limit, 16*limit,
               occurrences, len(rows), *checked_rank(n, p, q, rows, classify))


def union_scan(exe, ids, pq, classify):
    with ExitStack() as stack:
        streams = {mode: stack.enter_context(closing(traces(exe, mode, draws, ids)))
                   for mode, draws in SCHEDULE}
        for seed, idx, n in ids:
            sample = {}
            for mode, draws in SCHEDULE:
                for limit in ([1, 8] if draws == 8 else [1]):
                    s, i, modulus, prefix, count, rows = next(streams[mode])
                    require((s,i,modulus,prefix) == (seed,idx,n,limit), "union trace identity mismatch")
                    sample[mode, limit] = count, rows
            p, q = pq[n]
            complete = sample[3, 1][1]
            for y, record in sample[2, 1][1].items():
                require(complete.get(y) == record, "centered strip not contained in complete interval")
            for label, components in UNIONS.items():
                merged = {}
                occurrences = summed_unique = 0
                for key in components:
                    count, rows = sample[key]
                    occurrences += count
                    summed_unique += len(rows)
                    for y, record in rows.items():
                        require(merged.setdefault(y, record) == record, "cross-mode signed factors differ")
                yield (seed, idx, f"{n:x}", f"{p:x}", f"{q:x}", label, occurrences, summed_unique,
                       len(merged), summed_unique-len(merged), *checked_rank(n, p, q, merged, classify))
        for stream in streams.values():
            require(next(stream, None) is None, "extra input in union trace")


def report_unions(exe, ids, pq, classify):
    print("\t".join(UNION_FIELDS))
    totals = defaultdict(Counter)
    for row in union_scan(exe, ids, pq, classify):
        print(*row, sep="\t", flush=True)
        v = dict(zip(UNION_FIELDS, row, strict=True))
        c = totals[v["union"]]
        c["inputs"] += 1
        c["with_dependencies"] += bool(v["unit_nullity"])
        c["productive"] += v["divisor_hex"] != "0"
        for field in ("candidate_occurrences", "sum_component_unique", "unique_abs_sources",
                      "cross_component_repeats", "direct_nonunits", "unit_nullity", "productive_basis_vectors"):
            c[field] += v[field]
    for label, summary in totals.items():
        print(f"# union={label}", *(f"{k}={v}" for k,v in summary.items()), sep="\t")


def root_set(n):
    # Direct CRT sum over the Cartesian product of shifted local roots.
    # The native visitor instead successively lifts from a smaller modulus.
    from check_search import draws, factor_base
    b, primes, roots = factor_base(n)
    selected = next(draws(n, 1))
    expected = set()
    for mask in range(16):
        indices = [i for j,i in enumerate(selected) if mask & (1 << j)]
        m = math.prod(primes[i] for i in indices)
        for local in itertools.product(*(roots[i] for i in indices)):
            x = sum(z*(m//primes[i])*pow(m//primes[i], -1, primes[i])
                    for i,z in zip(indices,local)) % m
            center = (x+m//2) % m-m//2
            expected.add((mask,m,center))
    require(len(expected) == 81, "independent CRT enumeration incomplete")
    return b, expected


def expanded(exe, ids, pq, classify):
    for seed, idx, n in ids:
        p, q = pq[n]
        b, expected = root_set(n)
        trace = subprocess.run([str(exe.resolve()), "5", "1"], input=f"{n:x}\n", capture_output=True,
                               text=True, check=True)
        records = iter(trace.stdout.splitlines())
        require(next(records).split() == ["N", f"{n:x}"], "expanded header identity mismatch")
        rows = {}
        for number in range(1, 82):
            tag, a, h, x = next(records).split()
            mask, m, center = int(a), int(h), int(x)
            group = (mask, m, center)
            require(tag == "G" and group in expected, "wrong or repeated expanded progression")
            require((mask.bit_count() >= 3) == (number <= 48), "unexpected mode-4 prefix")
            expected.remove(group)
            for t in range(-256,257):
                tokens = next(records).split()
                require(tokens[:2] == ["R","1"] and int(tokens[2],16) == abs(b+center+m*t),
                        "candidate source differs from exact CRT progression")
                save_row(n, tokens, rows)
            if number in (48,81):
                mode = 4 if number == 48 else 5
                yield (seed, idx, f"{n:x}", f"{p:x}", f"{q:x}", mode, 1, number, number*513,
                       len(rows), *checked_rank(n, p, q, rows, classify, compact=True))
        require(not expected and next(records).split() == ["E", "1", "81", str(81*513)],
                "incomplete expanded trace")
        require(next(records, None) is None, "trailing expanded records")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("timing", type=Path)
    ap.add_argument("emitter", type=Path)
    ap.add_argument("--gp", default="gp", help="PARI/GP executable to certify the two input primes")
    ap.add_argument("--limit", type=int, default=96, help="first inputs, for smoke tests")
    ap.add_argument("--unions", action="store_true", help="emit only per-input unions of registered traces")
    ap.add_argument("--expanded", action="store_true", help="single draw, all roots of 5 or 16 divisors")
    args = ap.parse_args()
    require(1 <= args.limit <= 96, "invalid input limit")
    require(not (args.unions and args.expanded), "choose one diagnostic")
    self_test()
    from unrestricted_oracle import classify
    ids = cases_from(args.timing)[:args.limit]
    pq = certify_cases(ids, args.gp)
    if args.unions:
        report_unions(args.emitter, ids, pq, classify)
        return
    print("\t".join(FIELDS))
    report = defaultdict(Counter)
    records = (expanded(args.emitter, ids, pq, classify) if args.expanded else
               itertools.chain.from_iterable(scan(args.emitter, m, d, ids, pq, classify) for m,d in SCHEDULE))
    for row in records:
        print(*row, sep="\t", flush=True)
        observation = dict(zip(FIELDS, row, strict=True))
        c = report[observation["mode"], observation["draws"]]
        c["inputs"] += 1
        c["with_dependencies"] += bool(observation["unit_nullity"])
        c["productive"] += observation["divisor_hex"] != "0"
        c["direct_nonunits"] += observation["direct_nonunits"]
        for key in ("candidate_occurrences", "unique_abs_sources", "unit_nullity", "productive_basis_vectors"):
            c[key] += observation[key]
    for (mode, draws), summary in sorted(report.items()):
        print(f"# mode={mode} draws={draws}", *(f"{k}={v}" for k,v in summary.items()), sep="\t")


if __name__ == "__main__":
    main()
