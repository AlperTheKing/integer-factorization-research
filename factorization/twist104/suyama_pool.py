"""Pool nine prescribed Suyama starts on the public panel and verify every gcd."""
import csv
from collections import defaultdict
from fractions import Fraction
from math import gcd, lcm
from pathlib import Path

from coverage import direct
from random_starts import allowed_orders


def read(name):
    with Path(__file__).with_name(name).open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def combine(rows, column, p, q):
    a, b = (int(row[column]) for row in rows)
    return a + p * ((b - a) * pow(p, -1, q) % q)


def main():
    costs = {r["n_hex"]: Fraction(r["classic_wall_ns"]) for r in
             read("coverage_policies.tsv") if r["policy"] == "base2" and r["B1"] == "64"}
    curves = defaultdict(list)
    for row in read("suyama_orders.tsv"):
        curves[row["n_hex"], row["A"]].append(row)
    assert len(curves) == 66*9 and len(costs) == 66
    allowed = set(allowed_orders())
    print("B1\tany_split_inputs\tsplit_attempts\tboth_hit_attempts\tmissed_ns\ttotal_ns\tfree_speed")
    for bound in (64, 128, 256, 512):
        m = lcm(*range(1, bound+1))
        splits = set()
        both = successes = 0
        for (n_hex, sigma), rows in curves.items():
            n = int(n_hex, 16)
            p, q = (int(row["prime"]) for row in rows)
            assert p != q and p*q == n and all(r["status"] == "ok" for r in rows)
            a = combine(rows, "A_mod_p", p, q)
            x = combine(rows, "x_mod_p", p, q)
            hits = []
            for row in rows:
                order = int(row["order"])
                hits.append(order//gcd(order, m) in allowed)
            _, divisor = direct(n, a, Fraction(x), m)
            assert not divisor or (1 < divisor < n and n % divisor == 0)
            if hits[0] != hits[1]:
                assert divisor == (p if hits[0] else q), (bound, n_hex, sigma)
            elif not any(hits):
                assert not divisor, (bound, n_hex, sigma)
            both += all(hits)
            if divisor:
                successes += 1
                splits.add(n_hex)
        total = sum(costs.values())
        missed = sum(v for n,v in costs.items() if n not in splits)
        print(bound, len(splits), successes, both, float(missed), float(total),
              f"{float(total/missed):.6f}", sep="\t", flush=True)


if __name__ == "__main__":
    main()
