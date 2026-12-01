"""Summarize the paired held-out query positions (zero denotes a miss through 512)."""
import csv
import gzip
from pathlib import Path

here = Path(__file__).resolve().parent


def summarize(filename, key_fields, policies):
    with gzip.open(here / filename, "rt") as raw:
        rows = list(csv.DictReader(raw, delimiter="\t"))
    assert len({int(row["n"]) for row in rows}) == len(rows)
    groups = sorted({tuple(row[k] for k in key_fields) for row in rows})
    fields = list(key_fields) + ["budget", "inputs"]
    for name in policies:
        fields.extend([name + "_hits", name + "_query_sum"])
    if "prime_four" in policies:
        fields.extend(["odd_four_only", "prime_four_only"])
    print("\t".join(fields))
    for group in groups:
        panel = [r for r in rows if tuple(r[k] for k in key_fields) == group]
        for budget in (128, 512):
            values = list(group) + [budget, len(panel)]
            for name in policies:
                positions = [int(r[name]) for r in panel]
                assert all(0 <= v <= 512 for v in positions)
                values += [sum(0 < v <= budget for v in positions),
                           sum(min(budget, v or budget) for v in positions)]
            if "prime_four" in policies:
                pairs = [(0 < int(r["odd_four"]) <= budget, 0 < int(r["prime_four"]) <= budget)
                         for r in panel]
                values += [pairs.count((True, False)), pairs.count((False, True))]
            print("\t".join(map(str, values)))


if __name__ == "__main__":
    summarize("strata-rows.tsv.gz", ("bits", "panel"),
              ("old_first", "pooled_first", "shape_first", "combined_first"))
    summarize("prime-training-rows.tsv.gz", ("panel",),
              ("odd_pooled", "prime_pooled", "odd_four", "prime_four"))
