"""Summarize entire outputs and paired, input-stratified bootstrap ratios."""
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import random
import statistics
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "smooth_adaptive"))
from study import read_rows, save_rows
from bench import METHODS, ROTATIONS, ROSTER

CLOCKS = ("wall", "stage", "factor", "a4", "cpu")
ORDINARY = ("uniform", "balanced", "prime", "square-neighbor")
SHORT_POWERS = ("prime-square", "composite-cube", "composite-sixth")
LONG_POWERS = ("long-prime-base", "long-composite-base")


def group_name(family):
    if family in ORDINARY:
        return "short-ordinary"
    if family in SHORT_POWERS:
        return "short-powers"
    if family in LONG_POWERS:
        return "long-powers"
    if family == "long-exponent-mismatch":
        return "long-nonpower"
    raise ValueError(family)


def paired_ratios(panel, group, cases, med):
    comparisons = [
        (cap, "wall", m, "rust1") for cap in (1,2) for m in ("direct","parifull","flint","pari","rust0")
    ] + [(1,"stage",m,"rust1") for m in ("pari","flint","rust0")]
    cells = defaultdict(list)
    for i, case in enumerate(cases):
        cells[case["width"],case["family"]].append(i)
    ratios = []
    series = []
    for cap, metric, ref, candidate in comparisons:
        az = [med[r["id"],cap,ref][metric] for r in cases]
        bz = [med[r["id"],cap,candidate][metric] for r in cases]
        series.append((az,bz))
    draws = [[] for _ in comparisons]
    # Four formal inputs per cell. Precompute cell sums for all resamples;
    # the same stratified draws are used in both sides of each comparison.
    rng = random.Random(f"power-paired-bootstrap/{panel}/{group}")
    for cell in cells.values():
        assert len(cell)==4
    from itertools import product
    options = list(product(range(4),repeat=4))
    sampled = [[rng.randrange(256) for _ in cells] for _ in range(5000)]
    for j,(az,bz) in enumerate(series):
        part_a = [[sum(az[c[i]] for i in draw) for draw in options] for c in cells.values()]
        part_b = [[sum(bz[c[i]] for i in draw) for draw in options] for c in cells.values()]
        for draw in sampled:
            a = sum(arr[i] for arr,i in zip(part_a,draw))
            b = sum(arr[i] for arr,i in zip(part_b,draw))
            draws[j].append(a/b if b else float("nan"))
        draws[j].sort()
        cap,metric,ref,candidate = comparisons[j]
        ratios.append(dict(group=group,cap=cap,metric=metric,reference=ref,candidate=candidate,
            n=len(cases),ratio=round(sum(az)/sum(bz),6),low95=round(draws[j][124],6),
            high95=round(draws[j][4874],6),candidate_wins=sum(a>b for a,b in zip(az,bz))))
    return ratios


def analyze(panel):
    inputs = read_rows(HERE/f"{panel}_inputs.tsv.gz")
    labels = {r["id"]:r for r in inputs}
    assert len(labels)==185
    blocks = read_rows(HERE/f"{panel}_blocks.tsv")
    assert len(blocks)==len(ROSTER)*ROTATIONS
    rows = read_rows(HERE/f"{panel}_calls.tsv.gz")
    series = defaultdict(list)
    calls = defaultdict(int)
    for r in rows:
        case = labels[r["id"]]
        factors = [(int(p,16),int(e)) for p,e in (s.split("^") for s in case["factors"].split(","))]
        assert math.prod(p**e for p,e in factors)==int(case["n_hex"],16)
        assert math.gcd(*(e for _,e in factors))==int(case["max_exponent"])
        assert hashlib.sha256(case["factors"].encode()).hexdigest()==r["output_sha256"]
        assert int(r["calls"])==len(factors) and r["role"]==case["role"]
        assert int(r["exponent"])==(1 if r["method"] in ("direct","parifull") else int(case["max_exponent"]))
        series[r["id"],int(r["cap"]),r["method"]].append(r)
        calls[r["role"]]+=int(r["calls"])
    assert len(series)==len(inputs)*len(ROSTER)
    assert all(sorted(int(r["rotation"]) for r in xs)==list(range(ROTATIONS)) for xs in series.values())
    med = {k:{m:statistics.median(int(r[m+"_ns"]) for r in xs) for m in CLOCKS} for k,xs in series.items()}
    groups = defaultdict(list)
    for case in inputs:
        if case["role"]=="formal":
            groups[group_name(case["family"])].append(case)
            groups["family-"+case["family"]].append(case)
    summary, ratios = [], []
    for group,cases in groups.items():
        for cap,method in ROSTER:
            b = [r for r in blocks if int(r["cap"])==cap and r["method"]==method]
            result = dict(group=group,cap=cap,method=method,n=len(cases))
            for name in CLOCKS:
                result[name+"_us"] = round(statistics.mean(med[r["id"],cap,method][name] for r in cases)/1000,6)
            result["setup_ms"]=round(statistics.median(int(r["setup_ns"]) for r in b)/1e6,6)
            result["peak_MiB"]=round(max(int(r["peak_rss"]) for r in b)/2**20,5)
            summary.append(result)
        if not group.startswith("family-"):
            ratios.extend(paired_ratios(panel,group,cases,med))
    save_rows(HERE/f"{panel}_summary.tsv",summary)
    save_rows(HERE/f"{panel}_ratios.tsv",ratios)
    receipts = dict(calls=dict(calls),outputs=len(rows),formal=sum(r["role"]=="formal" for r in rows),
                    warm=sum(r["role"]=="warm" for r in rows),generated_inputs=len(inputs))
    (HERE/f"{panel}_check.json").write_text(json.dumps(receipts,indent=2)+"\n")
    print(panel, receipts)


if __name__=="__main__":
    for name in sys.argv[1:]:
        analyze(name)
