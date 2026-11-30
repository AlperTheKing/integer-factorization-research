"""Audit both A4 verdicts and nested clocks from the three published factoring panels."""
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
PANELS = (("", 48, 9), ("reduced_", 36, 8), ("interval_", 24, 10))
A4_HASH = "53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae"


def read_rows(path):
    with (gzip.open(path, "rt") if path.suffix == ".gz" else path.open()) as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def main():
    seen = set()
    total = 0
    for prefix, size, methods in PANELS:
        pins = json.loads((HERE / (prefix + "measurement-pins.json")).read_text())
        assert [v for k, v in pins.items() if Path(k).name == "liba4pair.dylib"] == [A4_HASH]
        panel = {row["n_hex"]: row for row in read_rows(HERE / (prefix + "inputs.tsv"))
                 if row["group"] == "balanced"}
        assert len(panel) == size and seen.isdisjoint(panel)
        seen.update(panel)
        runs = set()
        pair_times = defaultdict(list)
        for row in read_rows(HERE / (prefix + "calls.tsv.gz")):
            n = row["n_hex"]
            label = panel[n]
            p, q = [int(row[key], 16) for key in ("p_hex", "q_hex")]
            assert 1 < p < q and p * q == int(n, 16)
            assert (p, q) == (int(label["p_hex"], 16), int(label["q_hex"], 16))
            assert row["p_status"] == row["q_status"] == "2"
            a4, factor, wall = [int(row[key]) for key in ("a4_ns", "factor_ns", "wall_ns")]
            assert min(a4, factor) > 0 and a4 + factor <= wall
            key = (n, row["repeat"], row["workers"], row["arm"])
            assert key not in runs
            runs.add(key)
            if row["arm"] == "one":
                pair_times[row["workers"], n].append((a4, wall))
        arms = {key[3] for key in runs}
        assert len(arms) == methods
        assert runs == {(n, repeat, worker, arm) for n in panel for repeat in ("0", "1", "2")
                        for worker in ("1", "2") for arm in arms}
        total += len(runs)
        for worker in ("1", "2"):
            samples = [pair_times[worker, n] for n in panel]
            a4_mean = mean(median(a for a, _ in pairs) for pairs in samples)
            wall_mean = mean(median(w for _, w in pairs) for pairs in samples)
            print(prefix.rstrip("_") or "original", worker, f"{a4_mean / 1000:.2f} us",
                  f"{100 * a4_mean / wall_mean:.3f}% of complete time")
    print(f"{len(seen)} products, {total} requests, {2 * total} probable-prime verdicts")


if __name__ == "__main__":
    main()
