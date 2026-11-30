"""Summarize the separate Rust implementation comparison without pooling input classes."""
from collections import defaultdict
from statistics import mean, median

from analyze import HERE, groupings, interval, read, resampled_means, rounded, write


def main():
    arms = ("rust_quarter", "main_quarter", "main_stock", "tifa_quarter")
    panel = {r["n_hex"]: r for r in read(HERE / "inputs.tsv") if r["group"] != "warm"}
    ledger = defaultdict(dict)
    for r in read(HERE / "rust-calls.tsv.gz"):
        n = r["n_hex"]
        label = panel[n]
        for field in ("p_hex", "q_hex", "group", "seed", "bits"):
            assert r[field] == label[field]
        assert int(n, 16) == int(r["p_hex"], 16) * int(r["q_hex"], 16)
        assert r["p_status"] in ("1", "2") and r["q_status"] in ("1", "2")
        key = int(r["workers"]), r["arm"], n
        rep = int(r["repeat"])
        assert key[0] in (1, 2) and key[1] in arms and rep in range(3) and rep not in ledger[key]
        ledger[key][rep] = int(r["wall_ns"]) / 1e6
    expected = len(arms) * 2 * len(panel)
    if len(ledger) != expected or any(len(v) != 3 for v in ledger.values()) or read(HERE / "rust-failures.tsv"):
        raise ValueError("Incomplete supplementary comparison; inspect failures before reporting ratios")
    ratios = []
    for workers in (1, 2):
        costs = {(a, n): median(row.values()) for (w, a, n), row in ledger.items() if w == workers}
        for (seed, bits, group), ids in sorted(groupings(panel).items()):
            samples = resampled_means(ids, panel, costs, arms, 1999)
            candidate = mean(costs["rust_quarter", n] for n in ids)
            for ref in arms[1:]:
                rival = mean(costs[ref, n] for n in ids)
                lo, hi = interval([b / a for b, a in zip(samples[ref], samples["rust_quarter"])])
                ratios.append(dict(workers=workers, seed=seed, bits=bits, group=group, n=len(ids),
                                   reference=ref, rust_ms=rounded(candidate), reference_ms=rounded(rival),
                                   speed_ref_over_rust=rounded(rival / candidate), lo95=rounded(lo), hi95=rounded(hi)))
    write(HERE / "rust-ratios.tsv", ratios)


if __name__ == "__main__":
    main()
