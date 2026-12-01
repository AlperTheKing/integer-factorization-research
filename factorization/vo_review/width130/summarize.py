"""Check every recorded call and summarize warm full times in milliseconds."""
import csv
from collections import defaultdict
import gzip
import itertools
from pathlib import Path
import random
from statistics import mean, median

HERE = Path(__file__).resolve().parent
WIDTHS = (18, 28, 38, 48, 58, 65)
ARMS = ("sieve_scalar", "sieve_default", "full_scalar", "full_default", "msiqs", "flint", "tifa")
PAIRS = (("full_default", "msiqs"), ("full_default", "flint"), ("full_default", "tifa"),
         ("sieve_default", "msiqs"), ("sieve_default", "flint"), ("sieve_default", "tifa"))


def main():
    labels = {}
    with (HERE / "inputs.tsv").open() as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["panel"] == "warm":
                continue
            key = (r["panel"], int(r["width"]), int(r["idx"]))
            p, q, n = (int(r[k]) for k in ("p", "q", "n"))
            if key in labels or not (p < q and p*q == n and p.bit_length() == key[1]
                                      and q.bit_length() == 130-key[1] and n.bit_length() == 130):
                raise ValueError(("label", key))
            labels[key] = (p, q)
    keys = list(itertools.product(("a", "b"), WIDTHS, range(5)))
    if set(keys) != labels.keys():
        raise ValueError("incomplete manifest")
    raw = defaultdict(dict)
    failures = defaultdict(int)
    with gzip.open(HERE / "calls.tsv.gz", "rt") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            key = (r["panel"], int(r["width"]), int(r["idx"]))
            arm, rep = r["arm"], int(r["rep"])
            bucket = raw[key, arm]
            if arm not in ARMS or rep not in (0, 1, 2) or rep in bucket:
                raise ValueError(("extra measurement", key, arm, rep))
            ok = ((int(r["p"]), int(r["q"])) == labels[key]
                  and all(int(r[k]) in (1, 2) for k in ("a4_p", "a4_q")))
            if ok != bool(int(r["ok"])):
                raise ValueError(("validation flag", key, arm, rep))
            failures[key[1], arm] += int(not ok)
            bucket[rep] = int(r["full_ns"]) / 1e6
    if any(len(raw[key, arm]) != 3 for key in keys for arm in ARMS):
        raise ValueError("missing measurements")
    times = {k: median(v.values()) for k, v in raw.items()}
    with (HERE / "summary.tsv").open("w") as out, (HERE / "pairs.tsv").open("w") as pairs:
        w = csv.writer(out, delimiter="\t", lineterminator="\n")
        pw = csv.writer(pairs, delimiter="\t", lineterminator="\n")
        w.writerow(("small_bits", "arm", "inputs", "failed_calls", "mean_ms", "panel_a_ms", "panel_b_ms"))
        pw.writerow(("small_bits", "numerator", "denominator", "ratio_of_means", "low", "high", "numerator_wins"))
        for width in WIDTHS:
            groups = [[k for k in keys if k[:2] == (tag, width)] for tag in ("a", "b")]
            both = groups[0] + groups[1]
            rng = random.Random(481170 + width)
            draws = [sum((rng.choices(g, k=len(g)) for g in groups), []) for _ in range(10_000)]
            for arm in ARMS:
                failed = failures[width, arm]
                values = ([f"{mean(times[k, arm] for k in g):.6f}" for g in (both, *groups)]
                          if not failed else ["", "", ""])
                w.writerow((width, arm, len(both), failed, *values))
            for a, b in PAIRS:
                if failures[width, a] or failures[width, b]:
                    continue
                def ratio(group):
                    return sum(times[k, a] for k in group) / sum(times[k, b] for k in group)
                dist = sorted(ratio(g) for g in draws)
                pw.writerow((width, a, b, f"{ratio(both):.5f}", f"{dist[249]:.5f}",
                             f"{dist[9749]:.5f}", sum(times[k, a] < times[k, b] for k in both)))


if __name__ == "__main__":
    main()
