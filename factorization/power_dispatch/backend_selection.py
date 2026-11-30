"""Latency ceiling for hindsight selection among four measured conventional solvers.

Take the median of three external request times for each input/method first.
Charge a hypothetical selector the fastest of those medians on that input,
with zero selection cost. Exact ties favor the first method in METHODS.
"""
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
METHODS = ("tifa", "direct", "smooth28", "pari")


def read_gzip(filename):
    with gzip.open(HERE / filename, "rt") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def per_input(panel):
    labels = {r["id"]: r for r in read_gzip(f"{panel}_inputs.tsv.gz") if r["role"] == "formal"}
    assert set(labels) == {f"{panel}-{width}-{i}" for width in (192, 196, 200, 204) for i in range(8)}
    runs = defaultdict(dict)
    for row in read_gzip(f"ordinary_flint_{panel}_calls.tsv.gz"):
        ident, method = row["id"], row["method"]
        if method not in METHODS:
            continue
        c = labels[ident]
        assert row["status"] == "ok" and row["width"] == c["bits"]
        assert int(row["calls"]) == len(c["factors"].split(","))
        assert row["digest"] == sha256(c["factors"].encode()).hexdigest()
        samples = runs[ident, method]
        rot = int(row["rotation"])
        assert rot not in samples and int(row["external_ns"]) > 0
        samples[rot] = int(row["external_ns"])
    assert set(runs) == {(i, m) for i in labels for m in METHODS}
    assert all(set(s) == {0, 1, 2} for s in runs.values())
    return {i: {m: median(runs[i, m].values()) for m in METHODS} for i in labels}


def summarize(panel, values):
    winners = Counter()
    minima = []
    for times in values.values():
        selected = min(METHODS, key=times.__getitem__)
        winners[selected] += 1
        minima.append(times[selected])
    baseline = mean(t["tifa"] for t in values.values())
    oracle = mean(minima)
    return dict(panel=panel, inputs=len(values), tifa_mean_ms=round(baseline/1e6, 6),
                oracle_mean_ms=round(oracle/1e6, 6), tifa_over_oracle=round(baseline/oracle, 6),
                tifa_time_saved_pct=round(100*(1-oracle/baseline), 6),
                tifa_selected=winners["tifa"], flint_selected=winners["direct"],
                smooth28_selected=winners["smooth28"], pari_selected=winners["pari"])


if __name__ == "__main__":
    k, l = per_input("k"), per_input("l")
    assert k.keys().isdisjoint(l)
    rows = [summarize("K", k), summarize("L", l), summarize("K+L", k | l)]
    with (HERE / "backend_selection.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
