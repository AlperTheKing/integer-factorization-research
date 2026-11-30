"""Audit returned divisors against prime multiplicities; evaluate fixed paired comparisons."""
from collections import Counter, defaultdict
from itertools import product
import json
import math
import random
from statistics import mean, median

from bench import ARMS, PARALLEL, HERE, ROTATIONS, read_rows, save_rows, sha, subset
from inputs import FAMILIES, SEEDS

ORDINARY = ("uniform", "rough-uniform")
IN_RANGE = ("large-base", "mixed-small", "inverse-small", "composite-multiplier")
METRICS = ("wall", "cpu", "search", "factor", "a4", "stage")


def label_factors(c):
    factors = [(int(p, 16), int(e)) for p, e in (v.split("^") for v in c["factors"].split(","))]
    assert len(factors) == len(dict(factors)) and factors == sorted(factors)
    assert math.prod(p**a for p, a in factors) == int(c["n_hex"], 16)
    return factors


def audit(panel, parallel=False):
    cases = read_rows(HERE/f"{panel}_inputs.tsv.gz")
    arms, caps, name = ARMS, (1,), panel
    if parallel:
        cases = subset(cases)
        arms, caps, name = PARALLEL, (1, 2), f"parallel_{panel}"
    labels = {c["id"]: c for c in cases}
    blocks = read_rows(HERE/f"{name}_blocks.tsv")
    raw = read_rows(HERE/f"{name}_calls.tsv.gz")
    expected = set(product(arms, caps, range(ROTATIONS)))
    assert len(blocks) == len(expected)
    assert {(r["method"], int(r["cap"]), int(r["rotation"])) for r in blocks} == expected
    factors = {i: label_factors(c) for i, c in labels.items()}
    obs = defaultdict(dict)
    checks = Counter()
    for x in raw:
        ident, method, cap, rot = x["id"], x["method"], int(x["cap"]), int(x["rotation"])
        case = labels[ident]
        n = int(case["n_hex"], 16)
        d = int(x["divisor_hex"], 16)
        eligible = method != "pari" and n.bit_length() >= 192 and int(case["max_exponent"]) == 1
        assert (method, cap, rot) in expected and rot not in obs[ident,method,cap]
        assert x["role"] == case["role"] and int(x["attempt"]) == eligible
        assert int(x["calls"]) == len(factors[ident]) and x["output_sha256"] == sha(case["factors"].encode())
        assert int(x["exponent"]) == (1 if method == "pari" else int(case["max_exponent"]))
        assert not d or eligible and 1 < d < n and n % d == 0
        assert bool(d) == bool(int(x["pieces"]))
        times = {k: int(x[k+"_ns"]) for k in METRICS}
        assert times["wall"] >= sum(times[k] for k in ("stage","search","factor","a4"))
        obs[ident,method,cap][rot] = dict(d=d, **times)
        checks[case["role"]+"_outputs"] += 1
        checks[case["role"]+"_A4"] += len(factors[ident])
    assert len(obs) == len(labels)*len(arms)*len(caps)
    assert all(set(rots) == set(range(ROTATIONS)) for rots in obs.values())
    for ident, c in labels.items():
        n = int(c["n_hex"], 16)
        if n.bit_length() < 192 or int(c["max_exponent"]) != 1:
            continue
        pe = [(p, e) for p, e in factors[ident] if p <= 65535]
        raw_gcd = math.prod(p for p, e in pe)
        full_small = math.prod(p**e for p,e in pe)
        singles = math.prod(p for p, e in pe if e == 1)
        for cap, rot in product(caps, range(ROTATIONS)):
            returned = {m: obs[ident,m,cap][rot]["d"] for m in arms}
            if 1 < singles < n:
                for m in ("residual", "singleton", "stock_residual"):
                    if m in arms:
                        assert returned[m] == singles
            if c["family"] in IN_RANGE:
                assert returned["residual"] == int(c["s"])
                checks["predicted_multiplier_matches"] += 1
            if 1 < raw_gcd < n and not parallel:
                assert returned["raw_structured"] == returned["raw_wide"] == raw_gcd
                assert returned["smooth_part"] == (full_small if full_small<n else raw_gcd)
            if raw_gcd == 1:
                assert returned["stock_residual"] == returned["wide"]
                if not parallel:
                    assert returned["raw_wide"] == returned["smooth_part"] == returned["wide"]
                    assert returned["residual"] == returned["singleton"] == returned["structured_wide"] == returned["raw_structured"]
    (HERE/f"{name}_audit.json").write_text(json.dumps(checks, indent=2)+"\n")
    return cases, blocks, obs


def endpoints(samples):
    s = sorted(samples)
    return s[math.ceil(.025*len(s))-1], s[math.ceil(.975*len(s))-1]


def summarize(panel):
    cases, blocks, obs = audit(panel)
    formal = [c for c in cases if c["role"] == "formal"]
    summaries, ratios, sensitivity = [], [], {}
    med = {k: {field: median(x[field] for x in rots.values()) for field in METRICS}
           for k, rots in obs.items()}
    groups = {**{f: (f,) for f in FAMILIES}, "ordinary": ORDINARY, "bounded": IN_RANGE,
              "equal-mixture": FAMILIES}
    for name, families in groups.items():
        chosen = [c for c in formal if c["family"] in families]
        bins = [[c["id"] for c in chosen if c["family"]==f and int(c["cell"])==j]
                for f in families for j in range(4)]
        assert all(len(cell)==2 for cell in bins)
        keys = [c["id"] for c in chosen]
        rng = random.Random(f"dispatch-bootstrap/{panel}/{name}")
        draws = (list(product(range(4), repeat=4)) if len(bins)==4 else
                 [[rng.randrange(4) for _ in bins] for _ in range(5000)])
        clock, bs = {}, {}
        for m in ARMS:
            costs = {i: med[i,m,1]["wall"] for i in keys}
            clock[m] = mean(costs.values())
            twos = [(2*costs[a], costs[a]+costs[b], costs[a]+costs[b], 2*costs[b]) for a,b in bins]
            bs[m] = [sum(t[j] for t,j in zip(twos,draw,strict=True))/len(keys) for draw in draws]
            resources = [b for b in blocks if b["method"]==m]
            split = [obs[c["id"],m,1][r]["d"] for c in chosen for r in range(ROTATIONS)]
            smatches = sum(obs[c["id"],m,1][r]["d"]==int(c["s"]) for c in chosen
                           if int(c["s"])>1 for r in range(ROTATIONS))
            row = dict(family=name, method=m, inputs=len(keys), calls=len(split),
                       hits=sum(bool(d) for d in split), full_multiplier=smatches,
                       setup_ms=round(median(int(b["setup_ns"]) for b in resources)/1e6,6),
                       peak_MiB=round(max(int(b["peak_rss"]) for b in resources)/2**20,5))
            row.update({f+"_us": round(mean(med[i,m,1][f] for i in keys)/1000,5) for f in METRICS})
            summaries.append(row)
        pairs = [(m, "residual") for m in ARMS if m!="residual"]
        pairs += [("old","structured_wide"), ("wide","structured_wide"), ("raw_structured","singleton")]
        for ref,cand in pairs:
            low,high = endpoints(a/b for a,b in zip(bs[ref],bs[cand],strict=True))
            dlo,dhi = endpoints((a-b)/1e3 for a,b in zip(bs[ref],bs[cand],strict=True))
            ratios.append(dict(family=name,reference=ref,candidate=cand,n=len(keys),
                               ratio=round(clock[ref]/clock[cand],6),low95=round(low,6),high95=round(high,6),
                               saved_us=round((clock[ref]-clock[cand])/1e3,5),low_us=round(dlo,5),high_us=round(dhi,5),
                               wins=sum(med[i,ref,1]["wall"]>med[i,cand,1]["wall"] for i in keys)))
        if name in ("ordinary","bounded"):
            sensitivity[name] = (clock["wide"]-clock["residual"])/1e3
    a,b = sensitivity["ordinary"],sensitivity["bounded"]
    sensitivity["equality_bounded_share"] = -a/(b-a) if a*b<=0 and a!=b else None
    sensitivity["sign_convention"] = "microseconds saved per complete request relative to wide Brent"
    (HERE/f"{panel}_sensitivity.json").write_text(json.dumps(sensitivity,indent=2)+"\n")
    save_rows(HERE/f"{panel}_summary.tsv",summaries)
    save_rows(HERE/f"{panel}_ratios.tsv",ratios)


def parallel_summary(panel):
    cases, blocks, obs = audit(panel, True)
    formal = [c for c in cases if c["role"]=="formal"]
    rows = []
    for m,cap in product(PARALLEL,(1,2)):
        wall = [median(r["wall"] for r in obs[c["id"],m,cap].values()) for c in formal]
        rows.append(dict(method=m,cap=cap,inputs=len(formal),wall_ms=round(mean(wall)/1e6,6)))
    save_rows(HERE/f"{panel}_parallel_summary.tsv",rows)
    raw = read_rows(HERE/f"{panel}_queues.tsv")
    assert len(raw)==len(PARALLEL)*3*ROTATIONS
    assert {(r["method"],int(r["workers"]),int(r["rotation"])) for r in raw} == set(product(PARALLEL,(1,2,4),range(ROTATIONS)))
    ncalls = sum(len(c["factors"].split(",")) for c in formal)
    assert all(int(r["A4_calls"])==ncalls and int(r["inputs"])==len(formal) for r in raw)
    rows = []
    for m in PARALLEL:
        base = median(int(r["batch_ns"]) for r in raw if r["method"]==m and r["workers"]=="1")
        for w in (1,2,4):
            group = [r for r in raw if r["method"]==m and int(r["workers"])==w]
            wall = median(int(r["batch_ns"]) for r in group)
            rows.append(dict(method=m,workers=w,formal=len(formal),rate=round(len(formal)*1e9/wall,6),
                             scaling=round(base/wall,6),sum_peak_MiB=round(max(int(r["sum_worker_peak_bytes"]) for r in group)/2**20,5),
                             formal_A4=ncalls*ROTATIONS))
    save_rows(HERE/f"{panel}_queue_summary.tsv",rows)


if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage",choices=("latency","parallel"))
    ap.add_argument("panels",nargs="+",choices=SEEDS)
    args=ap.parse_args()
    for panel in args.panels:
        (summarize if args.stage=="latency" else parallel_summary)(panel)
