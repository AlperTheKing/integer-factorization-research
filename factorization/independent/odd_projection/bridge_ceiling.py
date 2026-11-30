"""Upper speed ratios for a speculative solver restricted to the specified whole-N collisions."""
from collections import defaultdict
import csv
import gzip
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent


def rows(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def key(row):
    return int(row["seed"]), int(row["id"])


def main():
    by_input = defaultdict(list)
    with gzip.open(HERE/"../../reference104/matched_new-cases.tsv.gz", "rt") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["policy"] == "general" and r["engine"] == "combined":
                by_input[key(r)].append(int(r["wall_ns"]))
    times = {k: statistics.median(v) for k, v in by_input.items()}
    census = rows("lattice_all.tsv")
    assert len(census) == len(times) == 132 and set(times) == {key(r) for r in census}
    labels = rows("lattice_triples.tsv")
    primes = rows("lattice_triples_prime.tsv")
    rank = rows("lattice_rank.tsv")
    attainable = {key(r) for r in labels if r["found"] == "1"}
    extracted = {key(r) for r in rank if r["found"] == "1"}
    extracted.update(key(r) for r in labels if r["scope"] == "unequal" and r["found"] == "1")
    assert attainable == extracted
    subfamilies = {
        "possible_nonidentity_even_with_unlimited_height": {key(r) for r in census if int(r["odd_gcd"]) > 1},
        "signed_single_or_double_height": {key(r) for r in census if r["min_height"] != "-" and int(r["min_height"]) <= 16384**2},
        "signed_triple_height": {key(r) for r in census if r["min_height"] != "-" and int(r["min_height"]) <= 16384**3},
        "positive_triples_arbitrary_labels": attainable,
        "positive_triples_prime_labels": {key(r) for r in primes if r["found"] == "1"},
    }
    total = sum(times.values())
    out = csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    out.writerow(["scope", "inputs_granted_free_solution", "direct_mean_us", "best_possible_mean_us", "max_speed_ratio"])
    for family, winners in subfamilies.items():
        remaining = total - sum(times[k] for k in winners)
        out.writerow([family,len(winners),f"{total/132000:.3f}",f"{remaining/132000:.3f}",f"{total/remaining:.6f}"])


if __name__ == "__main__":
    main()
