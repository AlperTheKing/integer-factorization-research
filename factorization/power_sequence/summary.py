"""Audit complete sequence outputs and summarize paired whole-input timings.

The outcome is the mean of within-integer rotation medians. Each family has
four equally weighted cells; the mixture gives equal weight to all families.
One input draw is shared across every method and worker budget in a contrast.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
import random
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "power_decomposition"
sys.path.insert(0, str(HERE.parent / "smooth_adaptive"))
sys.path.insert(0, str(HERE.parent / "allrelations104"))
sys.path.insert(0, str(PREVIOUS))
from panel_paths import PARI_LIB
from trace_check_atoms import Pari
from study import read_rows, save_rows

FAMILIES = ("fresh", "repeated", "above", "uniform", "short", "squarefree", "exact")
METHODS = ("image", "brent", "hybrid", "reverse", "tree", "pari")
ARMS = tuple(product((1, 2), METHODS))
ROTATIONS = range(3)
CLOCKS = ("wall", "cpu", "search", "stage", "factor", "a4")
MIXTURE = "equal-family-mixture"


def audit_inputs(panel):
    cases = read_rows(HERE / f"{panel}_inputs.tsv.gz")
    labels, moduli, primes = {}, set(), set()
    design = Counter()
    for case in cases:
        n = int(case["n_hex"], 16)
        vector = [tuple(item.split("^")) for item in case["factors"].split(",")]
        factors = [(int(p, 16), int(e)) for p, e in vector]
        assert all(p > 1 and e > 0 for p, e in factors)
        assert factors == sorted(factors) and len(set(p for p, _ in factors)) == len(factors)
        assert math.prod(p**e for p, e in factors) == n
        assert ",".join(f"{p:x}^{e}" for p, e in factors) == case["factors"]
        exponent = math.gcd(*(e for _, e in factors))
        assert n.bit_length() == int(case.get("bits", n.bit_length()))
        assert exponent == int(case.get("max_exponent", exponent))
        if case.get("k") and int(case["k"]) > 0:
            assert int(case["s"]) * int(case["b"]) ** int(case["k"]) == n
        ident = case["id"]
        assert ident not in labels and n not in moduli
        labels[ident] = (n, exponent, len(factors), case["role"], sha256(case["factors"].encode()).hexdigest())
        moduli.add(n)
        primes.update(p for p, e in factors)
        design[case["family"], int(case["cell"]), case["role"]] += 1

    expected = {(family, cell, role): count for family in FAMILIES for cell in range(4)
                for role, count in (("formal", 2), ("warm", 1))}
    assert design == expected, (design, expected)

    earlier = ["first", "repeat", "route1", "route2", "witness1", "witness2"]
    archives = [PREVIOUS / f"{name}_inputs.tsv.gz" for name in earlier]
    archives.append(HERE / f"{'b' if panel == 'a' else 'a'}_inputs.tsv.gz")
    for path in archives:
        assert moduli.isdisjoint(int(r["n_hex"], 16) for r in read_rows(path)), path

    oracle = Pari(PARI_LIB)
    try:
        for p in sorted(primes):
            stack = oracle.lib.get_avma()
            try:
                assert oracle.lib.isprime(oracle.lib.strtoi(str(p).encode())), p
            finally:
                oracle.lib.set_avma(stack)
    finally:
        oracle.lib.pari_close()
    return cases, labels, len(primes)


def audit_runs(panel, labels):
    blocks = read_rows(HERE / f"{panel}_blocks.tsv")
    expected = {(cap, method, rotation) for cap, method in ARMS for rotation in ROTATIONS}
    block_keys = {(int(r["cap"]), r["method"], int(r["rotation"])) for r in blocks}
    assert len(blocks) == len(expected) and block_keys == expected
    for b in blocks:
        assert int(b["setup_ns"]) > 0 and int(b["peak_rss"]) >= int(b.get("initial_rss", 1)) > 0
    if "order" in blocks[0]:
        for rotation in ROTATIONS:
            assert sorted(int(b["order"]) for b in blocks if int(b["rotation"]) == rotation) == list(range(len(ARMS)))

    observations = defaultdict(dict)
    decisions, requests = Counter(), Counter()
    for row in read_rows(HERE / f"{panel}_calls.tsv.gz"):
        ident = row["id"]
        n, exponent, size, role, digest = labels[ident]
        cap, method, rotation = int(row["cap"]), row["method"], int(row["rotation"])
        assert (cap, method, rotation) in expected and row["role"] == role
        assert row["output_sha256"] == digest and int(row["calls"]) == size
        if "exponent" in row:
            assert int(row["exponent"]) == (1 if method == "pari" else exponent)
        attempt = int(row["attempt"])
        eligible = method != "pari" and exponent == 1 and n.bit_length() >= 192
        assert attempt == int(eligible)
        d = int(row["divisor_hex"], 16)
        assert d == 0 or (attempt and 1 < d < n and n % d == 0)
        if "pieces" in row:
            assert bool(int(row["pieces"])) == bool(d)
        clocks = {c: int(row[c + "_ns"]) for c in CLOCKS}
        assert min(clocks.values()) >= 0 and clocks["wall"] > 0
        assert clocks["wall"] >= sum(clocks[c] for c in ("stage", "search", "factor", "a4"))
        assert attempt or clocks["search"] == 0
        assert method != "pari" or clocks["stage"] == 0
        bucket = observations[ident, cap, method]
        assert rotation not in bucket
        bucket[rotation] = {**clocks, "attempt": attempt, "divisor": d}
        decisions[role] += size
        requests[role] += 1

    assert len(observations) == len(labels) * len(ARMS)
    assert all(set(xs) == set(ROTATIONS) for xs in observations.values())
    medians = {k: {c: median(x[c] for x in xs.values()) for c in CLOCKS}
               for k, xs in observations.items()}
    for ident in labels:
        for cap in (1, 2):
            for rotation in ROTATIONS:
                direct = {method: observations[ident, cap, method][rotation]["divisor"]
                          for method in ("image", "brent")}
                for method, first, second in (("hybrid", "image", "brent"), ("reverse", "brent", "image")):
                    row = observations[ident, cap, method][rotation]
                    assert row["divisor"] == (direct[first] or direct[second]), (ident, cap, method, rotation)
                    row["first_hit"] = int(bool(direct[first]))
                    row["second_hit"] = int(not direct[first] and bool(direct[second]))
    return blocks, observations, medians, {"requests": requests, "a4_calls": decisions}


def draw_cell_indices(panel, group, cells):
    # Two resampled observations per cell produce (left,left), (left,right),
    # (right,left), (right,right). The middle two outcomes carry separate mass.
    if group != MIXTURE:
        return list(product(range(4), repeat=len(cells)))
    rng = random.Random(f"power-sequence/input-bootstrap/{panel}/{group}")
    return [[rng.randrange(4) for _ in cells] for rep in range(5000)]


def bootstrap_totals(cases, med, selections):
    bins = defaultdict(list)
    for case in cases:
        bins[case["family"], int(case["cell"])].append(case["id"])
    cells = [sorted(ids) for _, ids in sorted(bins.items())]
    assert all(len(ids) == 2 for ids in cells)
    totals = {}
    for cap, method in ARMS:
        values = [[med[ident, cap, method]["wall"] for ident in ids] for ids in cells]
        sums = [(2*a, a+b, a+b, 2*b) for a, b in values]
        totals[cap, method] = [sum(table[j] for table, j in zip(sums, pick, strict=True))
                              for pick in selections]
    return totals


def interval_row(group, cases, med, totals, reference, candidate):
    a = [med[r["id"], *reference]["wall"] for r in cases]
    b = [med[r["id"], *candidate]["wall"] for r in cases]
    draws = sorted(x/y for x, y in zip(totals[reference], totals[candidate], strict=True))
    return dict(family=group, reference=reference[1], ref_cap=reference[0], candidate=candidate[1],
                cap=candidate[0], n=len(cases), ratio=round(sum(a)/sum(b), 6),
                low95=round(draws[math.ceil(0.025*len(draws))-1], 6),
                high95=round(draws[math.ceil(0.975*len(draws))-1], 6),
                candidate_wins=sum(x > y for x, y in zip(a, b)), bootstrap_draws=len(draws))


def analyze(panel):
    cases, labels, prime_count = audit_inputs(panel)
    blocks, obs, med, receipt = audit_runs(panel, labels)
    summaries, ratios = [], []
    for family in (*FAMILIES, MIXTURE):
        inputs = [r for r in cases if r["role"] == "formal" and (family == MIXTURE or r["family"] == family)]
        strata = {(c["family"], int(c["cell"])) for c in inputs}
        draws = draw_cell_indices(panel, family, strata)
        totals = bootstrap_totals(inputs, med, draws)
        for cap, method in ARMS:
            raw = [r for c in inputs for r in obs[c["id"], cap, method].values()]
            peaks = [b for b in blocks if int(b["cap"]) == cap and b["method"] == method]
            row = dict(family=family, cap=cap, method=method, n=len(inputs), requests=len(raw),
                       search_calls=sum(r["attempt"] for r in raw), hit_calls=sum(bool(r["divisor"]) for r in raw),
                       first_hit_calls=sum(r.get("first_hit", 0) for r in raw),
                       second_hit_calls=sum(r.get("second_hit", 0) for r in raw),
                       setup_ms=round(median(int(b["setup_ns"]) for b in peaks)/1e6, 6),
                       peak_MiB=round(max(int(b["peak_rss"]) for b in peaks)/2**20, 6))
            for c in CLOCKS:
                row[c+"_us"] = round(mean(med[r["id"], cap, method][c] for r in inputs)/1000, 6)
            summaries.append(row)
        for cap in (1, 2):
            for method in METHODS:
                if method != "hybrid":
                    ratios.append(interval_row(family, inputs, med, totals, (cap, method), (cap, "hybrid")))
        for method in METHODS:
            ratios.append(interval_row(family, inputs, med, totals, (1, method), (2, method)))
    save_rows(HERE/f"{panel}_summary.tsv", summaries)
    save_rows(HERE/f"{panel}_ratios.tsv", ratios)
    receipt.update(generated_inputs=len(cases), proven_distinct_prime_labels=prime_count,
                   paired_order_checks=len(cases)*2*len(ROTATIONS)*2,
                   family_bootstrap_draws=256, mixture_bootstrap_draws=5000)
    (HERE/f"{panel}_audit.json").write_text(json.dumps(receipt, sort_keys=True, indent=2)+"\n")
    print(panel, "requests", dict(receipt["requests"]), "A4 calls", dict(receipt["a4_calls"]))


if __name__ == "__main__":
    names = sys.argv[1:] or ["a", "b"]
    if set(names) - {"a", "b"}:
        raise SystemExit("usage: python3 -B summary.py [a] [b]")
    for name in names:
        analyze(name)
