"""Audit the two structural panels and the distinct-input timing correction."""
import csv
import gzip
import math
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

from report import HERE, read


def main():
    with gzip.open(HERE / "structural.bin.gz", "rb") as handle:
        blob = handle.read()
    stride = len(blob) // 4
    assert len({blob[i * stride:(i + 1) * stride] for i in range(4)}) == 1
    with gzip.open(HERE / "orders.bin.gz", "rb") as handle:
        empirical = handle.read()
    offsets = {}
    start = 0
    units = [i for i in range(1, 630) if math.gcd(i, 630) == 1]
    for n0 in units:
        count = sum(r <= n0 * pow(r, -1, 630) % 630 for r in units)
        for cell in range(16):
            offsets[n0, cell] = start, count
            start += count
    assert start == stride
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(("panel", "sequence", "bits", "arm", "inputs", "extra_actual_rows",
                     "extra_certified_rows", "mean_classes", "extract_us", "complete_us"))
    seen = {int(r["n"]) for pan in ("primary", "confirmation") for r in read(pan + ".tsv")}
    for panel in ("struct_one", "struct_two"):
        labels = {int(r["n"]): (int(r["p"]), int(r["q"])) for r in read(panel + "_labels.tsv")}
        incidence = {int(r["n"]): r for r in read(panel + "_incidence.tsv")}
        assert len(labels) == 1024 and set(labels) == set(incidence) and not seen.intersection(labels)
        seen.update(labels)
        for sequence in ("times", "interleaved"):
            groups = defaultdict(dict)
            for r in read(panel + "_" + sequence + ".tsv.gz"):
                n, arm, a = int(r["n"]), r["arm"], int(r["pass"])
                assert labels[n] == (int(r["p"]), int(r["q"])) and math.prod(labels[n]) == n
                assert a not in groups[n, arm] and n.bit_length() == int(r["bits"])
                groups[n, arm][a] = r
            arms = ["cached630", "cost630", "learn630", "trainedHart", "Edwards", "unitCover"]
            if sequence == "times":
                arms.append("redisCover")
            assert len(groups) == len(arms) * len(labels)
            for bits in [32, 40]:
                for arm in arms:
                    classes, times, full, extra, certified = [], [], [], [], []
                    for n, r in incidence.items():
                        if n.bit_length() != bits:
                            continue
                        group = groups[n, arm]
                        assert set(group) == set(range(4))
                        row = group[0]
                        assert len({v["classes"] for v in group.values()}) == 1
                        classes.append(int(row["classes"]))
                        times.append(median(int(v["extract_ns"]) for v in group.values()) / 1000)
                        full.append(median(int(v["complete_ns"]) for v in group.values()) / 1000)
                        hits, cover = int(r["hit_rows"], 16), int(r["unit_rows"], 16)
                        assert cover == int(r["redistributed_rows"], 16) and cover & ~hits == 0
                        assert cover >> int(r["assigned_index"]) & 1
                        extra.append(hits.bit_count() - 1)
                        certified.append(cover.bit_count() - 1)
                        if arm in ("trainedHart", "Edwards"):
                            continue
                        pos, length = offsets[n % 630, (n >> (bits - 5)) & 15]
                        if arm == "cached630":
                            order = range(length)
                        elif arm in ("cost630", "learn630"):
                            off = 2 * (bits == 40) + (arm == "learn630")
                            order = empirical[off * stride + pos:off * stride + pos + length]
                        else:
                            order = blob[pos:pos + length]
                        assert next(i + 1 for i, j in enumerate(order) if hits >> j & 1) == classes[-1]
                    writer.writerow((panel, sequence, bits, arm, len(full), sum(extra), sum(certified),
                                     *(f"{mean(a):.3f}" for a in (classes, times, full))))


if __name__ == "__main__":
    main()
