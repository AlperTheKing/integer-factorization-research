"""Compare expanded prime-degree coverage against frozen full-service controls."""
from collections import Counter, defaultdict
import argparse
import json
import random
from statistics import mean, median

from broad_run import ARMS as OLD, BROAD, SEQ
from broad_panels import SEEDS as STRESS
from confirm import SEEDS as PRIMARY
from refined_run import OUT
from run import DRIVER, RUST, A4, IMAGE, BRENT, HERE, freeze, manifest, measure, read_rows, save_rows, sha

COMPLETE = OUT / "libcomplete_sequence.dylib"
TAIL = OUT / "libprime_tail.dylib"
CORE = OUT / "libcore_reference.dylib"
ARMS = {"complete": ("res2", COMPLETE), "original": OLD["broad_full_brent"],
        "brent8k": OLD["brent8k"], "core": ("res1", CORE)}
STRESS_FAMILIES = ("uniform", "above28", "prime-degree")
SEEDS = {**PRIMARY, **STRESS}


def config():
    paths = [DRIVER, RUST, A4, IMAGE, BRENT, BROAD, SEQ, TAIL, COMPLETE, CORE,
             OLD["brent8k"][1], HERE / "run.py", HERE / "completion_run.py",
             HERE / "completion_protocol.md", *(HERE / f"{s}_inputs.tsv.gz" for s in SEEDS)]
    return manifest(paths, ARMS, [1], 3)


def inputs(panel):
    return [r for r in read_rows(HERE / f"{panel}_inputs.tsv.gz")
            if panel in PRIMARY or r["family"] in STRESS_FAMILIES]


def arms(panel):
    return ARMS if panel in PRIMARY else {k: ARMS[k] for k in ("complete", "original")}


def analyze(panel):
    name = f"completion_{panel}"
    cases = inputs(panel)
    labels = {c["id"]: c for c in cases}
    methods = arms(panel)
    calls = read_rows(HERE / f"{name}_calls.tsv.gz")
    blocks = read_rows(HERE / f"{name}_blocks.tsv")
    times = defaultdict(dict)
    counts = Counter()
    for row in calls:
        ident, method, rotation = row["id"], row["method"], int(row["rotation"])
        c = labels[ident]
        assert method in methods and row["role"] == c["role"] and int(row["cap"]) == 1
        assert row["output_sha256"] == sha(c["factors"].encode())
        assert int(row["calls"]) == len(c["factors"].split(","))
        divisor = int(row["divisor_hex"], 16)
        n = int(c["n_hex"], 16)
        assert not divisor or 1 < divisor < n and n % divisor == 0
        if method in ("complete", "core") and panel in PRIMARY:
            assert divisor == int(c["s"])
        if method == "complete" and c["family"] == "prime-degree" and int(c["k"]) <= 127:
            assert divisor == int(c["s"])
        assert rotation not in times[ident, method]
        times[ident, method][rotation] = {k: int(row[f"{k}_ns"]) for k in ("wall", "search", "cpu")}
        if c["role"] == "formal":
            counts["formal_calls"] += 1
            counts["formal_A4"] += int(row["calls"])
    assert len(times) == len(labels) * len(methods) and all(set(v) == {0, 1, 2} for v in times.values())
    observed_blocks = {(b["method"], int(b["cap"]), int(b["rotation"])) for b in blocks}
    assert len(blocks) == len(observed_blocks)
    assert observed_blocks == {(method, 1, rot) for method in methods for rot in range(3)}
    values = {key: {k: median(v[k] for v in group.values()) for k in ("wall", "search", "cpu")}
              for key, group in times.items()}
    summaries, ratios = [], []
    for family in sorted({c["family"] for c in cases}):
        formal = [c for c in cases if c["role"] == "formal" and c["family"] == family]
        strata = [[c["id"] for c in formal if int(c["cell"]) == cell] for cell in range(4)]
        assert all(len(ids) == (8 if panel in PRIMARY else 2) for ids in strata)
        costs = {}
        for method in methods:
            group = [values[c["id"], method] for c in formal]
            costs[method] = [values[c["id"], method]["wall"] for c in formal]
            resources = [r for r in blocks if r["method"] == method]
            row = dict(family=family, method=method, n=len(formal),
                       setup_ms=round(median(int(r["setup_ns"]) for r in resources)/1e6, 5),
                       peak_MiB=round(max(int(r["peak_rss"]) for r in resources)/2**20, 5))
            row.update({k + "_us": round(mean(v[k] for v in group)/1e3, 5) for k in ("wall", "search", "cpu")})
            summaries.append(row)
        pos = {c["id"]: i for i, c in enumerate(formal)}
        rng = random.Random(f"coverage-completion/{panel}/{family}")
        draws = [[pos[rng.choice(ids)] for ids in strata for _ in ids] for _ in range(10000)]
        denominators = [sum(costs["complete"][i] for i in sample) for sample in draws]
        for method in methods:
            if method == "complete":
                continue
            raw = costs[method]
            boot = sorted(sum(raw[i] for i in sample)/den for sample, den in zip(draws, denominators, strict=True))
            ratios.append(dict(family=family, baseline=method, candidate="complete", n=len(formal),
                               ratio=round(sum(raw)/sum(costs["complete"]), 6),
                               low95=round(boot[249], 6), high95=round(boot[9749], 6)))
    save_rows(HERE / f"{name}_summary.tsv", summaries)
    save_rows(HERE / f"{name}_ratios.tsv", ratios)
    (HERE / f"{name}_audit.json").write_text(json.dumps(counts, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "analyze", *SEEDS))
    action = parser.parse_args().action
    pins = HERE / "completion_pins.json"
    if action == "freeze":
        freeze(pins, config())
    elif action == "analyze":
        for panel in SEEDS:
            analyze(panel)
    else:
        assert json.loads(pins.read_text()) == config()
        measure("completion_" + action, SEEDS[action], arms(action), (1,), 3, inputs(action), HERE, "completion")
