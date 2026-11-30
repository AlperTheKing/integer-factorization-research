"""Independent integer-arithmetic check of every call in the bounded row-divisor study."""
import argparse
import csv
import gzip
from collections import Counter
from math import gcd, isqrt, lcm
from pathlib import Path


ARMS = ("tifa", "unpowered", "root_only", "row_divisors", "smooth_order")
FIELDS = ("hit", "rows", "divisors", "powers", "saturated", "peak_divisors")
PRIMES = [p for p in range(2, 128) if all(p % d for d in range(2, isqrt(p) + 1))]
SMOOTH_EXP = lcm(*range(1, 65))


def divisors_of_smooth_part(value):
    assert value > 0
    divisors = [1]
    support = set()
    for p in PRIMES:
        power = 1
        previous = divisors.copy()
        while value % p == 0:
            value //= p
            power *= p
            divisors.extend(d * power for d in previous)
        if power != 1:
            support.add(p)
    return divisors, support


def signed_checks(n, x, divisors, exponent):
    root = pow(x, exponent, n)
    product = 1
    hits = []
    for b in divisors:
        image = pow(b, exponent, n)
        for sign in (-1, 1):
            term = root + sign * image
            product = product * term % n
            g = gcd(term, n)
            if 1 < g < n:
                hits.append((b, sign, g))
    batch = gcd(product, n)
    assert not (batch == 1 and hits)
    if 1 < batch < n:
        assert hits and all(g == batch for _, _, g in hits)  # squarefree semiprimes
    return batch, hits


def probe(n, arm, positions):
    stats = dict.fromkeys(FIELDS, 0)
    hits_at = []
    if arm == "tifa":
        return stats, hits_at
    odd = (n - 1) // ((n - 1) & -(n - 1))
    exponent = {"unpowered": 1, "root_only": odd, "row_divisors": odd, "smooth_order": SMOOTH_EXP}[arm]
    powered_primes = set()
    for x in positions:
        stats["rows"] += 1
        g = gcd(x, n)
        if 1 < g < n:
            stats["hit"] = 1
            hits_at.append((x, "root_gcd", [(1, 0, g)]))
            break
        assert g == 1 and x * x > n
        divisors, support = ([1], set()) if arm == "root_only" else divisors_of_smooth_part(x * x - n)
        stats["divisors"] += len(divisors)
        stats["peak_divisors"] = max(stats["peak_divisors"], len(divisors))
        if exponent != 1:
            stats["powers"] += 1 + len(support - powered_primes)
            powered_primes.update(support)
        batch, hits = signed_checks(n, x, divisors, exponent)
        stats["saturated"] += batch == n
        if hits:
            stats["hit"] = 1
            hits_at.append((x, batch, hits))
            break
    return stats, hits_at


def positive_controls():
    assert sorted(divisors_of_smooth_part(4 * 27 * 137)[0]) == [1, 2, 3, 4, 6, 9, 12, 18, 27, 36, 54, 108]
    assert signed_checks(35, 6, [1], 1) == (35, [(1, -1, 5), (1, 1, 7)])
    assert signed_checks(35, 36, [1], 1) == (35, [])
    assert probe(77, "unpowered", [11])[0]["hit"] == 1
    n, x = 23711, 741
    assert x*x - n == 2*5*107*491
    divisors, _ = divisors_of_smooth_part(x*x - n)
    assert sorted(divisors) == [1, 2, 5, 10, 107, 214, 535, 1070]
    stats, result = probe(n, "row_divisors", [x])
    assert stats["divisors"] == 8 and stats["saturated"] == 1
    assert result == [(x, n, [(10, -1, 131), (10, 1, 181)])]
    assert probe(n, "unpowered", [x])[0]["hit"] == 0
    assert probe(n, "root_only", [x])[0]["hit"] == 0
    smooth, recovered = probe(n, "smooth_order", [x])
    assert smooth["saturated"] == 1 and not recovered
    for arm in ARMS[1:]:
        stats, result = probe(n, arm, [x])
        print("quartet", arm, stats["hit"], stats["saturated"], result, sep="\t")


def verify(directory):
    with (directory / "divisor-inputs.tsv").open() as stream:
        inputs = list(csv.DictReader(stream, delimiter="\t"))
    assert len(inputs) == len({r["n_hex"] for r in inputs}) == 132
    assert Counter(int(r["bits"]) for r in inputs) == {width: 4 for width in range(72, 105)}
    expected = {}
    totals = {arm: Counter() for arm in ARMS}
    for r in inputs:
        n = int(r["n_hex"], 16)
        p, q = (int(r[key], 16) for key in ("p_hex", "q_hex"))
        assert p != q and p*q == n and n.bit_length() == int(r["bits"])
        start = isqrt(n) + 1
        for arm in ARMS:
            stats, result = probe(n, arm, range(start, start + 16))
            expected[arm, r["n_hex"]] = stats
            total = totals[arm]
            for field, value in stats.items():
                if field == "peak_divisors":
                    total[field] = max(total[field], value)
                else:
                    total[field] += value
            for x, batch, hits in result:
                assert all(g in (p, q) for _, _, g in hits)
                print("split", arm, r["n_hex"], x - start, x, batch, hits, sep="\t")
    seen = set()
    with gzip.open(directory / "divisor-calls.tsv.gz", "rt") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            key = row["arm"], row["n_hex"]
            rep = int(row["rep"])
            assert key in expected and 0 <= rep < 10 and (key, rep) not in seen
            seen.add((key, rep))
            for field in FIELDS:
                assert int(row[field]) == expected[key][field], (key, rep, field, row[field], expected[key][field])
    assert len(seen) == 10 * len(expected)
    print("arm", *FIELDS, sep="\t")
    for arm in ARMS:
        print(arm, *(totals[arm][key] for key in FIELDS), sep="\t")
    print(f"verified {len(inputs)} products, {len(expected)} arm/input paths and {len(seen)} measured calls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    positive_controls()
    verify(args.directory)
