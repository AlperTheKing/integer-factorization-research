"""Summarize retrospective two-arm routing ceilings from the saved complete timings."""
import csv
import gzip
import statistics
from collections import defaultdict
from pathlib import Path


def read_medians(path):
    samples = defaultdict(lambda: defaultdict(dict))
    with gzip.open(path, "rt") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            arm = row["arm"]
            if arm not in ("base", "msiqs"):
                continue
            key = row["panel"], int(row["bits"]), int(row["n"])
            series = samples[key][arm]
            rep = int(row["rep"])
            assert rep not in series
            series[rep] = int(row["complete_ns"])
    rows = []
    for (panel, bits, _), arms in samples.items():
        a, b = arms["base"], arms["msiqs"]
        assert len(a) == 4 and a.keys() == b.keys()
        rows.append((panel, bits, statistics.median(a.values()), statistics.median(b.values())))
    assert len(rows) == 46
    return rows


def summarize(label, width, rows):
    count = len(rows)
    a = sum(row[2] for row in rows)
    b = sum(row[3] for row in rows)
    oracle = sum(min(x, y) for _, _, x, y in rows)
    by_bits = defaultdict(lambda: [0, 0])
    for _, bits, x, y in rows:
        by_bits[bits][0] += x
        by_bits[bits][1] += y
    width_oracle = sum(min(pair) for pair in by_bits.values())
    wins = sum(x < y for _, _, x, y in rows)
    ties = sum(x == y for _, _, x, y in rows)
    times_ms = [f"{v / count / 1e6:.3f}" for v in (a, b, width_oracle, oracle)]
    best = min(a, b)
    print(label, width, count, wins, count - wins - ties, ties, *times_ms,
          f"{best / width_oracle:.4f}", f"{best / oracle:.4f}", sep="\t")


def main():
    rows = read_medians(Path(__file__).with_name("calls.tsv.gz"))
    print("panel\tbits\tn\tvo_wins\tms_wins\tties\tvo_ms\tms_ms\twidth_oracle_ms"
          "\tinput_oracle_ms\twidth_speedup\tinput_speedup")
    for group, panels in [("first", {"first"}), ("second", {"second"}), ("historical", {"neon"}),
                          ("fresh", {"first", "second"}), ("all", {"first", "second", "neon"})]:
        subset = [r for r in rows if r[0] in panels]
        for width in sorted({r[1] for r in subset}):
            summarize(group, width, [r for r in subset if r[1] == width])
        if len({r[1] for r in subset}) > 1:
            summarize(group, "all", subset)


if __name__ == "__main__":
    main()
