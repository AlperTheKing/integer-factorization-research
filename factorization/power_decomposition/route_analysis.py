"""Audit the frozen power router and compare complete per-input times."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
import math
import random
from statistics import mean, median
import sys

from analysis import CLOCKS, HERE, group_name, read_rows, save_rows
sys.path.insert(0, str(HERE))
from panel import SHORT, LONG, SHORT_WIDTHS, LONG_WIDTHS, Pari, PARI_LIB

METHODS = ("direct", "parifull", "hrust", "hpari", "hflint", "hgmp")
ARMS = tuple(product((1, 2), METHODS))
ROTATIONS = 5
DRAWS = 5000
GROUPS = ("short-ordinary", "short-powers", "long-powers", "long-nonpower")
RAW = tuple(product(range(4), repeat=4))


def audit_inputs(panel):
    cases = read_rows(HERE / f"{panel}_inputs.tsv.gz")
    labels = {}
    seen = set()
    primes = set()
    counts = Counter()
    for case in cases:
        ident, role, family = (case[f] for f in ("id", "role", "family"))
        width, bits = int(case["width"]), int(case["bits"])
        n = int(case["n_hex"], 16)
        parts = [tuple(x.split("^")) for x in case["factors"].split(",")]
        parts = [(int(p, 16), int(e)) for p, e in parts]
        assert len(set(p for p, _ in parts)) == len(parts)
        assert parts == sorted(parts) and all(p >= 2 and e >= 1 for p, e in parts)
        assert ",".join(f"{p:x}^{e}" for p, e in parts) == case["factors"]
        assert math.prod(p**e for p, e in parts) == n and n.bit_length() == bits
        exponent = math.gcd(*(e for _, e in parts))
        assert exponent == int(case["max_exponent"])
        assert (group_name(family) in ("short-powers", "long-powers")) == (exponent > 1)
        assert bits == width if width in SHORT_WIDTHS else width <= bits <= width + 56
        assert ident not in labels and n not in seen
        seen.add(n)
        primes.update(p for p, _ in parts)
        labels[ident] = (role, exponent, len(parts), sha256(case["factors"].encode()).hexdigest())
        counts[width, family, role] += 1
    expected = {(width, family, role): size for width in (*SHORT_WIDTHS, *LONG_WIDTHS)
                for family in (SHORT if width in SHORT_WIDTHS else LONG)
                for role, size in (("formal", 4), ("warm", 1))}
    assert counts == expected
    for other in ("first", "repeat", "route1", "route2"):
        path = HERE / f"{other}_inputs.tsv.gz"
        if other != panel and path.exists():
            assert seen.isdisjoint(int(r["n_hex"], 16) for r in read_rows(path))
    oracle = Pari(PARI_LIB)
    try:
        for p in sorted(primes):
            stack = oracle.lib.get_avma()
            assert oracle.lib.isprime(oracle.lib.strtoi(str(p).encode()))
            oracle.lib.set_avma(stack)
    finally:
        oracle.lib.pari_close()
    return cases, labels, len(primes)


def audit_runs(panel, labels):
    blocks = read_rows(HERE / f"{panel}_blocks.tsv")
    runs = [(int(b["rotation"]), int(b["cap"]), b["method"]) for b in blocks]
    expected = {(r, cap, method) for r in range(ROTATIONS) for cap, method in ARMS}
    assert set(runs) == expected and len(runs) == len(expected)
    for rotation in range(ROTATIONS):
        assert sorted(int(b["order"]) for b in blocks if int(b["rotation"]) == rotation) == list(range(len(ARMS)))
    for b in blocks:
        assert int(b["setup_ns"]) > 0 and int(b["peak_rss"]) >= int(b["initial_rss"]) > 0
    series = defaultdict(dict)
    decisions, requests, routes = Counter(), Counter(), Counter()
    for row in read_rows(HERE / f"{panel}_calls.tsv.gz"):
        ident, cap, method = row["id"], int(row["cap"]), row["method"]
        rotation = int(row["rotation"])
        role, max_exp, num_factors, digest = labels[ident]
        assert (rotation, cap, method) in expected and role == row["role"]
        assert digest == row["output_sha256"] and num_factors == int(row["calls"])
        has_stage = method not in ("direct", "parifull")
        exponent = int(row["exponent"])
        assert exponent == (max_exp if has_stage else 1)
        clocks = {k: int(row[k + "_ns"]) for k in CLOCKS}
        assert min(clocks.values()) >= 0 and clocks["wall"] > 0
        assert clocks["wall"] >= clocks["stage"] + clocks["factor"] + clocks["a4"]
        assert has_stage or clocks["stage"] == 0
        key = ident, cap, method
        assert rotation not in series[key]
        series[key][rotation] = clocks
        requests[role] += 1
        decisions[role] += num_factors
        if has_stage:
            backend = "PARI" if exponent == 1 else "FLINT"
            routes[f"{role}/{cap}/{method}/{backend}"] += 1
    assert len(series) == len(labels) * len(ARMS)
    assert all(set(v) == set(range(ROTATIONS)) for v in series.values())
    med = {k: {clock: median(x[clock] for x in v.values()) for clock in CLOCKS} for k,v in series.items()}
    return med, blocks, dict(requests=requests, a4_calls=decisions, routes_implied_by_verified_exponent=routes)


def stratified_totals(panel, group, cases, med):
    cells = defaultdict(list)
    ids = [r["id"] for r in cases]
    for i, case in enumerate(cases):
        cells[case["width"], case["family"]].append(i)
    assert all(len(c) == 4 for c in cells.values())
    rng = random.Random(f"power-router-bootstrap/{panel}/{group}")
    choices = [[rng.randrange(len(RAW)) for _ in cells] for _ in range(DRAWS)]
    totals = {}
    for cap, method in ARMS:
        metrics = ("wall", "stage") if cap == 1 and method.startswith("h") else ("wall",)
        for metric in metrics:
            values = [med[i,cap,method][metric] for i in ids]
            sums = [[sum(values[c[index]] for index in draw) for draw in RAW] for c in cells.values()]
            boot = [sum(s[j] for s,j in zip(sums, indices)) for indices in choices]
            totals[cap,method,metric] = (values, boot)
    return totals


def percentiles(values, probability):
    ordered = sorted(values)
    return (ordered[math.ceil(len(ordered)*probability) - 1],
            ordered[math.ceil(len(ordered)*(1-probability)) - 1])


def difference_profile(ordinary, powers):
    """Intervals of w in [0,1] where the linear candidate-minus-reference cost is negative."""
    if ordinary < 0 and powers < 0:
        return "all", ""
    if ordinary >= 0 and powers >= 0:
        return "none", ""
    threshold = ordinary / (ordinary-powers)
    return ("above" if powers < ordinary else "below"), round(threshold, 8)


def prevalence(panel, group_totals):
    rows = []
    for cap in (1, 2):
        costs = []
        for group in ("short-ordinary", "short-powers"):
            totals = group_totals[group]
            hybrid, hb = totals[cap,"hrust","wall"]
            pari, pb = totals[cap,"parifull","wall"]
            n = len(hybrid)
            costs.append(((mean(hybrid) - mean(pari)) / 1000,
                          [(a-b)/n/1000 for a,b in zip(hb, pb)]))
        (oc, ob), (pc, pb) = costs
        # 97.5% endpoint intervals give an approximate simultaneous 95% rectangle by union bound.
        ol, oh = percentiles(ob, .0125)
        pl, ph = percentiles(pb, .0125)
        point, threshold = difference_profile(oc, pc)
        possible, pt = difference_profile(ol, pl)
        supported, st = difference_profile(oh, ph)
        # If either cost can reach zero, avoid conditioning a threshold interval on selected bootstrap draws.
        if ol > 0 and ph < 0 or oh < 0 and pl > 0:
            bounds = [o/(o-p) for o,p in product((ol,oh),(pl,ph))]
            status, low, high = "interior", round(min(bounds),8), round(max(bounds),8)
        elif oh < 0 and ph < 0:
            status, low, high = "favorable-throughout", "", ""
        elif ol > 0 and pl > 0:
            status, low, high = "unfavorable-throughout", "", ""
        else:
            status, low, high = "crossover-unidentified", "", ""
        rows.append(dict(panel=panel,cap=cap,ordinary_delta_us=round(oc,6),
                         ordinary_lo=round(ol,6),ordinary_hi=round(oh,6),
                         power_delta_us=round(pc,6),power_lo=round(pl,6),power_hi=round(ph,6),
                         point_faster=point,point_threshold=threshold,status=status,
                         threshold_lo=low,threshold_hi=high,possibly_faster=possible,
                         possible_cutoff=pt,supported_faster=supported,supported_cutoff=st))
    return rows


def analyze(panel):
    inputs, labels, prime_labels = audit_inputs(panel)
    med, blocks, receipt = audit_runs(panel, labels)
    groups = defaultdict(list)
    for case in inputs:
        if case["role"] == "formal":
            groups[group_name(case["family"])].append(case)
            groups["family-" + case["family"]].append(case)
    summary, ratios, totals = [], [], {}
    for group,cases in groups.items():
        for cap,method in ARMS:
            bs = [b for b in blocks if int(b["cap"]) == cap and b["method"] == method]
            row = dict(group=group,cap=cap,method=method,n=len(cases))
            row.update({c+"_us": round(mean(med[r["id"],cap,method][c] for r in cases)/1000,6) for c in CLOCKS})
            row.update(setup_ms=round(median(int(b["setup_ns"]) for b in bs)/1e6,6),
                       peak_MiB=round(max(int(b["peak_rss"]) for b in bs)/2**20,5))
            summary.append(row)
        if group not in GROUPS:
            continue
        tt = totals[group] = stratified_totals(panel,group,cases,med)
        comparisons = [(cap, "wall", m) for cap,m in ARMS if m != "hrust"]
        comparisons.extend((1, "stage", m) for m in ("hgmp","hpari","hflint"))
        for cap,metric,ref in comparisons:
            a, ab = tt[cap,ref,metric]
            b, bb = tt[cap,"hrust",metric]
            low, high = percentiles([x/y for x,y in zip(ab,bb)], .025)
            ratios.append(dict(group=group,cap=cap,metric=metric,reference=ref,candidate="hrust",
                n=len(cases),ratio=round(sum(a)/sum(b),6),low95=round(low,6),high95=round(high,6),
                candidate_wins=sum(x>y for x,y in zip(a,b))))
    save_rows(HERE / f"{panel}_summary.tsv", summary)
    save_rows(HERE / f"{panel}_ratios.tsv", ratios)
    save_rows(HERE / f"{panel}_breakeven.tsv", prevalence(panel,totals))
    receipt.update(generated_inputs=len(inputs),prime_labels=prime_labels,bootstrap_draws=DRAWS)
    (HERE / f"{panel}_check.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(panel, dict(receipt["requests"]), dict(receipt["a4_calls"]), flush=True)


if __name__ == "__main__":
    panels = sys.argv[1:] or ["route1", "route2"]
    if set(panels) - {"route1","route2"}:
        raise SystemExit("usage: python3 -B route_analysis.py [route1] [route2]")
    for name in panels:
        analyze(name)
