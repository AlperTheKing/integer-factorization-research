"""Causal replay of fresh oriented norm points on fixed archived 96-bit SIQS streams."""
import csv
import gzip
import hashlib
import json
from collections import Counter
from functools import lru_cache
from itertools import groupby
from math import gcd, isqrt, prod

from norm_pairs import ARCH, HERE, SquareRoots, decode, fresh_points, over_base, row_key, sum_factors

GRID = HERE.parent / "tifa104/tune-grid.tuning"


@lru_cache(maxsize=16384)
def is_prime(n):
    if n < 2 or n % 2 == 0:
        return n == 2
    return all(n % p for p in range(3, isqrt(n) + 1, 2))


def configured_base(n, k):
    configurations = [line.split() for line in GRID.read_text().splitlines()
                      if line and line[0].isdigit()]
    count = int(next(row[1] for row in reversed(configurations) if int(row[0]) <= n.bit_length()))
    base = [2]
    p = 3
    while len(base) < count:
        if is_prime(p) and pow(n * k, (p - 1) // 2, p) in (0, 1):
            base.append(p)
        p += 2
    return base


def archived_streams():
    # Grouping by stream is for disk I/O; the solver only receives an iterator over its arrivals.
    def key(row):
        return int(row["n_hex"], 16), int(row["k"])
    with gzip.open(ARCH, "rt") as stream:
        rows = (row for row in csv.DictReader(stream, delimiter="\t") if row["bits"] == "96")
        yield from groupby(rows, key=key)


def candidate_points(d, u, r, height):
    points = set(fresh_points(d, u, r, height))
    points.discard((abs(u), 1))
    for x, y in sorted(points):
        q, remainder = divmod(x*x - d*y*y, r)
        assert remainder == 0
        yield x, y, q


def replay(n, k, rows, heights=(0, 1, 4)):
    base = configured_base(n, k)
    indices = {p: i for i, p in enumerate([-1, *base])}
    product = prod(base)
    mutable = {h: (SquareRoots(n, list(indices)), set(), Counter(), {}) for h in heights}
    first = {}
    observed = set()
    d = n*k
    prev_seq = 0
    for pos, batch in groupby(rows, lambda row: int(row["positions"])):
        for row in batch:
            seq, u, r = (int(row[key]) for key in ("seq", "raw_u", "residual"))
            assert seq == prev_seq + 1
            prev_seq = seq
            f = decode(row["base_factors"])
            observed.update(p for p in f if p > 1)  # audit only, never influences a decision
            assert set(f) <= set(indices) and u*u-d == r*prod(p**e for p,e in f.items())
            action = row["action"]
            native = None
            if r == 1:
                assert action == "full"
                native = row_key(n, u, f, indices)
            elif r in first:
                v, previous_f = first[r]
                if abs(v) != abs(u):
                    assert action == "match"
                    native = row_key(n, u*v*pow(r, -1, n) % n, sum_factors(f, previous_f), indices)
                else:
                    assert action == "duplicate"
            else:
                assert action == "insert"
                first[r] = u, f
                # No access to the archive's residual_factors annotation.
                if not is_prime(r) or gcd(r, 2*d) != 1:
                    continue
                inv_r = pow(r, -1, n)
                for h, (elimination, completed, counts, _) in mutable.items():
                    if h == 0:
                        continue
                    counts["anchors"] += 1
                    for x, y, q in candidate_points(d, u, r, h):
                        counts["tested"] += 1
                        factors = over_base(q, base, product)
                        if factors is None or gcd(x, n) != 1:
                            continue
                        counts["smooth_unit"] += 1
                        key = row_key(n, u*x*inv_r % n, sum_factors(f, factors), indices)
                        if key in completed:
                            counts["already_seen"] += 1
                            continue
                        counts["accepted"] += 1
                        completed.add(key)
                        elimination.add(key, pos)
            if native is not None:
                for elimination, completed, counts, _ in mutable.values():
                    if native not in completed:
                        completed.add(native)
                        elimination.add(native, pos)
        for elimination, _, counts, final in mutable.values():
            if not final and elimination.position is not None:
                assert elimination.position == pos
                final.update(position=pos, tested=counts["tested"])
    return dict(n_hex=f"{n:x}", k=k, base_size=len(base), base_max=base[-1],
                configured_unobserved_primes=sorted(set(base)-observed),
                modes={str(h): dict(full=dict(c), through_first=end) for h, (_, _, c, end) in mutable.items()})


def main():
    audit = json.loads((HERE / "norm_audit.json").read_text())
    reference = {(int(s["n_hex"], 16), s["k"]): s for s in audit["streams"]}
    checked = []
    for (n,k), rows in archived_streams():
        stream = replay(n, k, rows)
        target = reference[n, k]
        for h, result in stream["modes"].items():
            assert result["through_first"]["position"] == target["first_productive"][h]
            assert result["through_first"]["tested"] == target["points_through_first"].get(h, 0)
            if h != "0":
                assert result["full"].get("accepted", 0) == target["scans"][h].get("distinct_added_rows", 0)
        checked.append(stream)
    assert len(checked) == len(reference) == 16
    output = dict(archive_sha256=hashlib.sha256(ARCH.read_bytes()).hexdigest(),
                  configuration_sha256=hashlib.sha256(GRID.read_bytes()).hexdigest(), streams=checked)
    (HERE / "norm_online.json").write_text(json.dumps(output, indent=2)+"\n")
    print(f"{len(checked)} causal stream replays agree at H=0,1,4")


if __name__ == "__main__":
    main()
