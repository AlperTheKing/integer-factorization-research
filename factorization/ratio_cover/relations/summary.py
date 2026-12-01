"""Verify factor outputs across every pass; print per-width work and elapsed times."""
import csv
import gzip
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
ARMS = ("hart", "equal", "characters", "edwards", "flint")


def read(panel):
    with (HERE / f"{panel}_labels.tsv").open() as f:
        labels = {int(r["n"]): tuple(int(r[k]) for k in ("p", "q"))
                  for r in csv.DictReader(f, delimiter="\t")}
    assert len(labels) == 96 and all(p * q == n for n, (p, q) in labels.items())
    groups = defaultdict(dict)
    with gzip.open(HERE / f"{panel}_times.tsv.gz", "rt") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            n, arm, rep = int(r["n"]), r["arm"], int(r["pass"])
            assert labels[n] == (int(r["p"]), int(r["q"]))
            assert int(r["bits"]) == n.bit_length() and arm in ARMS
            assert rep not in groups[n, arm]
            groups[n, arm][rep] = r
    assert len(groups) == len(labels) * len(ARMS)
    for group in groups.values():
        assert set(group) == set(range(4))
        assert len({(r["stage"], r["index"], r["unequal_pairs"]) for r in group.values()}) == 1
    return groups


def main():
    with (HERE / "oracle.tsv").open() as f:
        oracle = {(r["panel"], int(r["n"])): int(r["all"])
                  for r in csv.DictReader(f, delimiter="\t")}
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(("panel", "bits", "arm", "direct_hits", "inputs", "mean_capped_index",
                     "unequal_pairs", "mean_extract_us", "mean_complete_us"))
    for panel in ("primary", "confirmation"):
        groups = read(panel)
        for bits in (40, 48, 56, 60):
            for arm in ARMS:
                cases = [v for (n, a), v in groups.items() if a == arm and n.bit_length() == bits]
                count = sum(v[0]["stage"] in ("square", "relation") for v in cases)
                cost = [mean(median(int(r[col]) for r in v.values()) for v in cases) / 1000
                        for col in ("extract_ns", "complete_ns")]
                idx = mean(int(v[0]["index"]) for v in cases)
                matches = sum(int(v[0]["unequal_pairs"]) for v in cases)
                writer.writerow((panel, bits, arm, count, len(cases), f"{idx:.2f}", matches,
                                 *(f"{x:.3f}" for x in cost)))
            ideal = [i for (dataset, n), i in oracle.items() if dataset == panel and n.bit_length() == bits]
            writer.writerow((panel, bits, "all_dependencies_oracle", sum(i > 0 for i in ideal),
                             len(ideal), f"{mean(i or 512 for i in ideal):.2f}", "NA", "NA", "NA"))


if __name__ == "__main__":
    main()
