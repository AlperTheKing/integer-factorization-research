"""Audit saved menus and reproduce the aggregate work comparison."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent


def load(name):
    with (HERE / name).open() as handle:
        return [{k: int(v) if k != "method" else v for k, v in row.items()}
                for row in csv.DictReader(handle, delimiter="\t")]


def check_labels(rows):
    labels = {}
    for r in rows:
        n, p, q, bits = (r[k] for k in ("n", "p", "q", "bits"))
        assert p < q and p * q == n and p.bit_length() == q.bit_length() == bits // 2
        assert n.bit_length() == bits and labels.setdefault(n, (p, q)) == (p, q)
    return labels


def select(rows, **conditions):
    return [r for r in rows if all(r[k] == v for k, v in conditions.items())]


def avg(rows, key):
    return mean(r[key] for r in rows)


def show(*columns):
    print("\t".join(f"{x:.3f}" if isinstance(x, float) else str(x) for x in columns))


def main():
    simple, pieces, sieve = (load(name + ".tsv") for name in ("cases", "pieces", "sieve"))
    labs = [check_labels(r) for r in (simple, pieces, sieve)]
    assert [len(d) for d in labs] == [96, 48, 24]
    assert len(set.union(*(set(d) for d in labs))) == 168
    assert len(simple) == 96 * 7 and len(pieces) == 48 * 3 * 5 and len(sieve) == 24 * 8
    show("experiment", "bits", "m", "inputs", "reference_count", "orbit_same_baby_count", "orbit_own_baby_count")
    for bits in (28, 36, 44, 48):
        for m in sorted({r["m"] for r in simple}):
            part = select(simple, bits=bits, m=m)
            show("one_interval", bits, m, len(part), avg(part, "all_cost"),
                 avg(part, "mixed_fixed_babies_cost"), avg(part, "mixed_cost"))
    for bits in (36, 44, 48):
        for m in (60, 105, 210):
            part = select(pieces, bits=bits, m=m)
            mid = select(part, method="midpoint_dp")
            orb = select(part, method="any_dp")
            show("grid", bits, m, len(mid), avg(mid, "cost"), avg(orb, "matched_cost"), avg(orb, "cost"))
        per_input = defaultdict(list)
        for r in select(sieve, bits=bits):
            per_input[r["n"]].append(r)
        baseline = [min(v, key=lambda r: (r["midpoint_cost"], r["period"])) for v in per_input.values()]
        orbit = [min(r["orbit_cost"] for r in v) for v in per_input.values()]
        show("grid_filtered", bits, 210, len(orbit), avg(baseline, "midpoint_cost"),
             avg(baseline, "orbit_matched_cost"), mean(orbit))


if __name__ == "__main__":
    main()
