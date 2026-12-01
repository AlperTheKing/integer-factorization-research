"""Cross-check every completed factor pair, timing pass and first hit against row incidence."""
import csv
import gzip
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
ARMS = ("cached630", "cost630", "learn630", "trainedHart", "Edwards")


def read(name):
    file = HERE / name
    with (gzip.open(file, "rt") if file.suffix == ".gz" else file.open()) as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def main():
    if len(sys.argv) > 1:
        data = Path(sys.argv[1]).read_bytes()
    else:
        with gzip.open(HERE / "orders.bin.gz", "rb") as f:
            data = f.read()
    units = [j for j in range(630) if math.gcd(j, 630) == 1]
    offsets = {}
    size = 0
    for n0 in range(630):
        if n0 not in units:
            continue
        count = sum(j <= (n0 * pow(j, -1, 630)) % 630 for j in units)
        for cell in range(16):
            offsets[n0, cell] = (size, count)
            size += count
    assert size * 4 == len(data)
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(("panel", "bits", "arm", "inputs", "extra_witness_inputs", "mean_hit_rows", "mean_own_rank",
                     "mean_first_rank", "early_extra_hits", "mean_raw_candidates", "mean_square_checks", "extract_us", "complete_us"))
    seen = set()
    for panel in ("primary", "confirmation"):
        inc = {int(r["n"]): r for r in read(panel + "_incidence.tsv")}
        labels = {int(r["n"]): (int(r["p"]), int(r["q"])) for r in read(panel + "_labels.tsv")}
        assert len(labels) == 1024 and set(labels) == set(inc) and not seen.intersection(labels)
        assert all(p * q == n for n, (p, q) in labels.items())
        seen.update(labels)
        grouped = defaultdict(dict)
        for r in read(panel + "_times.tsv.gz"):
            n, a, t = int(r["n"]), r["arm"], int(r["pass"])
            assert (int(r["p"]), int(r["q"])) == labels[n]
            assert t not in grouped[n, a] and a in ARMS and int(r["bits"]) == n.bit_length()
            grouped[n, a][t] = r
        assert len(grouped) == len(labels)*len(ARMS)
        for bits in (32, 40):
            ns = [n for n in labels if n.bit_length() == bits]
            for arm_id, arm in enumerate(ARMS):
                times = [[], []]
                ranks, own, squares, raw, multiplicity = [], [], [], [], []
                for n in ns:
                    g = grouped[n, arm]
                    assert sorted(g) == [0, 1, 2, 3]
                    assert len({tuple(v[k] for k in ("front", "classes", "candidates", "squares")) for v in g.values()}) == 1
                    for dest, key in zip(times, ("extract_ns", "complete_ns")):
                        dest.append(median(int(v[key]) for v in g.values()))
                    raw.append(int(g[0]["candidates"]))
                    squares.append(int(g[0]["squares"]))
                    if arm_id >= 3:
                        continue
                    r = inc[n]
                    mask = int(r["hit_rows"], 16)
                    multiplicity.append(mask.bit_count())
                    ix, length = offsets[(n % 630, (n >> (bits-5)) & 15)]
                    assert length == int(r["orbits"]) and int(r["hits"]) == multiplicity[-1]
                    offset = ((2 * (bits == 40) + arm_id - 1) * size + ix)
                    order = list(range(length)) if arm_id == 0 else list(data[offset:offset+length])
                    assert sorted(order) == list(range(length))
                    own.append(order.index(int(r["assigned_index"])) + 1)
                    ranks.append(next(i+1 for i, j in enumerate(order) if mask >> j & 1))
                    assert ranks[-1] == int(g[0]["classes"])
                work = ["NA"] * 5
                if ranks:
                    work = [sum(v > 1 for v in multiplicity), f"{mean(multiplicity):.3f}", f"{mean(own):.3f}",
                            f"{mean(ranks):.3f}", sum(a > b for a, b in zip(own, ranks))]
                writer.writerow((panel, bits, arm, len(ns), *work, f"{mean(raw):.3f}", f"{mean(squares):.3f}",
                                 *(f"{mean(t)/1000:.3f}" for t in times)))


if __name__ == "__main__":
    main()
