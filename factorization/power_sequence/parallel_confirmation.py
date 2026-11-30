"""Compare single-number latency and independent input queues for three fixed policies."""
import argparse
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import platform
import random
from statistics import mean, median, stdev
import subprocess

import broad_throughput as queue
from completion_run import ARMS as COMPLETION, PRIMARY, TAIL
from run import A4, BRENT, DRIVER, HERE, IMAGE, RUST, freeze, measure, read_rows, save_rows, sha
from broad_run import BROAD
import study

ARMS = {name: COMPLETION[name] for name in ("complete", "original", "brent8k")}
ROTATIONS = 3
WORKERS = (1, 2, 4)
CAPS = (1, 2)
PINS = HERE / "parallel_confirmation_pins.json"
PARI = Path("/private/tmp/tifa104-pari-paired-lib/lib/libpari.a")


def native_dependencies(binaries):
    """Follow absolute-linked paths; macOS system dependencies are in its shared cache."""
    pending = list(binaries)
    seen, system = set(), set()
    while pending:
        binary = pending.pop().resolve()
        if binary in seen:
            continue
        seen.add(binary)
        lines = subprocess.check_output(["otool", "-L", str(binary)], text=True).splitlines()[1:]
        for line in lines:
            name = line.strip().split(" (compatibility version", 1)[0]
            if name.startswith("/usr/lib/") or name.startswith("/System/Library/"):
                system.add(name)
            elif name.startswith("@rpath/") and Path(name).name == binary.name:
                continue  # Darwin dylib install name for the top-level A4 module
            elif Path(name).is_absolute():
                pending.append(Path(name))
            else:
                raise ValueError(f"unresolved runtime dependency of {binary}: {name}")
    return seen, system


def config():
    binaries = [DRIVER, RUST, A4, IMAGE, BRENT, BROAD, TAIL, *(lib for _, lib in ARMS.values())]
    inputs = [HERE / f"{panel}_inputs.tsv.gz" for panel in PRIMARY]
    earlier = json.loads((HERE / "completion_pins.json").read_text())["hashes"]
    assert all(sha(p.read_bytes()) == earlier[p.name] for p in binaries + inputs)
    shared, system = native_dependencies(binaries)
    previous = HERE.parent / "power_decomposition"
    sources = [Path(__file__), Path(study.__file__), HERE / "parallel_confirmation.md",
               HERE / "run.py", HERE / "broad_throughput.py", HERE / "completion_run.py",
               HERE / "completion_pins.json", previous / "driver_build.json"]
    pari_hash = json.loads((previous / "driver_build.json").read_text())["sha256"][PARI.name]
    assert sha(PARI.read_bytes()) == pari_hash
    return dict(seeds=PRIMARY, arms={m:[token,str(lib)] for m,(token,lib) in ARMS.items()},
                caps=list(CAPS), queue_workers=list(WORKERS), rotations=ROTATIONS,
                sha256={str(p):sha(p.read_bytes()) for p in sorted(set(inputs+sources+[PARI]) | shared)},
                uname=list(platform.uname()), macos_build=subprocess.check_output(
                    ["sw_vers", "-buildVersion"], text=True).strip(), system_libraries=sorted(system))


def parallel_reference_rows(panel):
    rows = read_rows(HERE / f"{panel}_inputs.tsv.gz")
    assert len(rows) == len({r["n_hex"] for r in rows}) == 36
    assert Counter(r["role"] for r in rows) == {"warm":4,"formal":32}
    for row in rows:
        parts = [s.split("^") for s in row["factors"].split(",")]
        assert len(parts) == 3 and math.prod(int(p,16)**int(e) for p,e in parts) == int(row["n_hex"],16)
    return rows


def measure_all():
    assert len(read_rows(HERE / "batch_f" / "batch_summary.tsv")) > 0
    assert len(read_rows(HERE / "flint_subset_h_ratios.tsv")) == 10
    if any(k.startswith("DYLD_") for k in os.environ):
        raise RuntimeError("unexpected dynamic loader overrides")
    os.environ.update(SEQUENCE_IMAGE_LIB=str(IMAGE), SEQUENCE_BROAD_LIB=str(BROAD),
                      SEQUENCE_TAIL_LIB=str(TAIL), SEQUENCE_BRENT_LIB=str(BRENT))
    queue.ARMS.update(ARMS)
    for panel, seed in PRIMARY.items():
        cases = parallel_reference_rows(panel)
        measure(f"parallel_{panel}", seed, ARMS, CAPS, ROTATIONS, cases, HERE, "extended-parallel")
        records = []
        for rot in range(ROTATIONS):
            rng = random.Random(f"extended-parallel-queue/{seed}/{rot}")
            warm, formal = ([r for r in cases if r["role"] == kind] for kind in ("warm", "formal"))
            rng.shuffle(warm)
            rng.shuffle(formal)
            roster = [(m,w) for m in ARMS for w in WORKERS]
            rng.shuffle(roster)
            for slot,(method,workers) in enumerate(roster):
                result = queue.run(method, workers, seed + rot * 5689, warm, formal)
                assert result["A4_calls"] == 96 and result["inputs"] == 32
                records.append(dict(rotation=rot,slot=slot,seed=seed+rot*5689,**result))
            save_rows(HERE / f"parallel_{panel}_queues.tsv",records)
            print(panel,"queue rotation",rot+1,flush=True)


def comparisons(levels):
    for level in levels:
        for method in ("original","brent8k"):
            yield (method,level),("complete",level)
    for method in ARMS:
        for level in levels[1:]:
            yield (method,levels[0]),(method,level)


def log_interval(values):
    assert len(values) == ROTATIONS and all(v > 0 for v in values)
    v = [math.log(x) for x in values]
    center = mean(v)
    width = 4.302652729696142 * stdev(v) / math.sqrt(len(v))
    return [round(math.exp(x),6) for x in (center,center-width,center+width)]


def ratio_row(panel, source, reference, candidate, stats):
    return dict(panel=panel, metric=source, reference=reference[0], ref_workers=reference[1],
                candidate=candidate[0], candidate_workers=candidate[1], ratio=round(stats[0],6),
                low95=round(stats[1],6), high95=round(stats[2],6))


def latency(panel, cases):
    calls = read_rows(HERE / f"parallel_{panel}_calls.tsv.gz")
    blocks = read_rows(HERE / f"parallel_{panel}_blocks.tsv")
    labels = {c["id"]:c for c in cases}
    formal = [c["id"] for c in cases if c["role"] == "formal"]
    group = defaultdict(dict)
    for row in calls:
        method, cap, rot = row["method"],int(row["cap"]),int(row["rotation"])
        c = labels[row["id"]]
        assert row["role"] == c["role"] and row["output_sha256"] == sha(c["factors"].encode())
        assert int(row["calls"]) == 3 and int(row["attempt"]) == int(row["exponent"]) == 1
        d, n = int(row["divisor_hex"],16), int(c["n_hex"],16)
        assert (not d or 1 < d < n and n % d == 0) and bool(int(row["pieces"])) == bool(d)
        assert method != "complete" or d == int(c["s"])
        observations = group[method,cap,c["id"]]
        assert rot not in observations
        observations[rot] = row
    assert set(group) == {(m,k,c["id"]) for m in ARMS for k in CAPS for c in cases}
    blockset = {(r["method"],int(r["cap"]),int(r["rotation"])) for r in blocks}
    assert len(blocks) == len(blockset) and blockset == {(m,k,r) for m in ARMS for k in CAPS for r in range(3)}
    assert all(set(v) == set(range(3)) for v in group.values())
    summaries, ratios, costs = [], [], {}
    for method in ARMS:
        for cap in CAPS:
            times = [group[method,cap,i] for i in formal]
            metric = lambda field: [median(int(r[field]) for r in v.values()) for v in times]
            costs[method,cap] = metric("wall_ns")
            resource = [r for r in blocks if r["method"] == method and int(r["cap"]) == cap]
            summaries.append(dict(panel=panel,method=method,cap=cap,formal_inputs=32,
                               mean_wall_us=round(mean(costs[method,cap])/1000,6),
                               mean_cpu_us=round(mean(metric("cpu_ns"))/1000,6),
                               peak_MiB=round(max(int(r["peak_rss"]) for r in resource)/2**20,6),
                               A4_formal=sum(int(r["calls"]) for v in times for r in v.values())))
    rng = random.Random(f"extended-parallel-latency-bootstrap/{panel}")
    strata = [[i for i, ident in enumerate(formal) if int(labels[ident]["cell"]) == c] for c in range(4)]
    assert all(len(x) == 8 for x in strata)
    draws = [[rng.choice(z) for z in strata for _ in z] for _ in range(10000)]
    boots = {k:[sum(series[i] for i in draw) for draw in draws] for k,series in costs.items()}
    for ref,cand in comparisons(CAPS):
        samples = sorted(x/y for x,y in zip(boots[ref],boots[cand],strict=True))
        ratios.append(ratio_row(panel,"single_latency",ref,cand,
                      (sum(costs[ref])/sum(costs[cand]),samples[249],samples[9749])))
    return summaries, ratios


def throughput(panel):
    raw = read_rows(HERE / f"parallel_{panel}_queues.tsv")
    group = defaultdict(dict)
    for r in raw:
        k,rot = (r["method"],int(r["workers"])),int(r["rotation"])
        assert int(r["inputs"]) == 32 and int(r["A4_calls"]) == 96
        assert 0 < int(r["batch_ns"]) and int(r["sum_call_cpu_ns"]) > 0
        assert rot not in group[k] and int(r["seed"]) == PRIMARY[panel]+rot*5689
        group[k][rot] = r
    assert set(group) == {(m,w) for m in ARMS for w in WORKERS}
    assert all(set(s) == set(range(3)) for s in group.values())
    summaries, ratios, walls = [],[],{}
    for (m,w),runs in group.items():
        walls[m,w] = [int(runs[i]["batch_ns"]) for i in range(3)]
        rate,lo,hi = log_interval([32e9/x for x in walls[m,w]])
        summaries.append(dict(panel=panel,method=m,workers=w,formal_inputs=32,products_s=rate,
                       rate_low95=lo,rate_high95=hi,
                       max_sum_peak_MiB=round(max(int(r["sum_worker_peak_bytes"]) for r in runs.values())/2**20,6),
                       median_batch_cpu_ms=round(median(int(r["sum_call_cpu_ns"]) for r in runs.values())/1e6,6),
                       A4_formal=sum(int(r["A4_calls"]) for r in runs.values())))
    for ref,cand in comparisons(WORKERS):
        estimates = log_interval([x/y for x,y in zip(walls[ref],walls[cand],strict=True)])
        ratios.append(ratio_row(panel,"queue_throughput",ref,cand,estimates))
    return sorted(summaries,key=lambda r:(r["method"],r["workers"])),ratios


def analyze():
    records = {k:[] for k in ("latency","throughput","ratios")}
    for panel in PRIMARY:
        a,b = latency(panel,parallel_reference_rows(panel))
        c,d = throughput(panel)
        records["latency"].extend(a)
        records["throughput"].extend(c)
        records["ratios"].extend(b+d)
    for name,rows in records.items():
        save_rows(HERE / f"parallel_{name}.tsv",rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","run","analyze"))
    action = parser.parse_args().action
    if action == "freeze":
        freeze(PINS, config())
    else:
        assert json.loads(PINS.read_text()) == config()
        (measure_all if action == "run" else analyze)()
