"""Summarize paired within-half interval extraction phases. Use only completed rotations."""
import csv
import random
import statistics
import sys
from collections import defaultdict


def main(path):
    with open(path) as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    grouped = defaultdict(dict)
    outcomes = {}
    capacities = {}
    for row in rows:
        case = int(row["bits"]), row["n_hex"]
        outcome = int(row["pairs"]), row["hash_hex"]
        key = *case, row["method"]
        assert outcomes.setdefault(case, outcome) == outcome
        assert capacities.setdefault(key, int(row["vector_capacity_bytes"])) == int(row["vector_capacity_bytes"])
        reps = grouped[key]
        rep = int(row["round"])
        assert rep not in reps
        reps[rep] = int(row["ns"])
    assert all(set(v) == set(range(1, 9)) for v in grouped.values())
    bits = sorted({width for width, _ in outcomes})
    print("bits\tmethod\tinputs\tmean_us\tratio_direct_over_method\tpaired_lo95\tpaired_hi95\tmedian_capacity_kib")
    for width in bits:
        cases = sorted(n for b, n in outcomes if b == width)
        for method in ("direct", "gap", "sum", "gap_sum"):
            samples = [(statistics.median(grouped[width,n,"direct"].values()),
                        statistics.median(grouped[width,n,method].values())) for n in cases]
            def ratio(pairs):
                return sum(a for a,_ in pairs) / sum(b for _,b in pairs)
            rng = random.Random(21901)
            boot = sorted(ratio(rng.choices(samples,k=len(cases))) for _ in range(9999))
            wall_us = statistics.mean(b for _,b in samples) / 1000
            kib = statistics.median(capacities[width,n,method] for n in cases) / 1024
            print(width,method,len(cases),f"{wall_us:.3f}",f"{ratio(samples):.4f}",
                  f"{boot[249]:.4f}",f"{boot[9749]:.4f}",f"{kib:.1f}",sep="\t")


if __name__ == "__main__":
    main(sys.argv[1])
