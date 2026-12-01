"""Audit the paired holdout receipts without running any factoring implementation."""
import argparse
import csv
import importlib.util
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
# The archived runner also imports a different, older module named measure.
spec = importlib.util.spec_from_file_location("holdout_schedule", HERE / "measure.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)
WIDTHS = ("pooled", "198", "200", "206")
AUX = ("upstream_threaded", 2)
METRICS = ("latency", "wall", "cpu", "factor", "a4")


def save(name, rows):
    path = HERE / name
    temp = path.with_suffix(path.suffix + ".partial")
    with temp.open("w") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def audit_pins(check_binaries):
    pins = json.loads((HERE / "pins.json").read_text())
    direct = json.loads((HERE / "references/pins.json").read_text())
    vo = json.loads((HERE / "build.json").read_text())
    earlier = json.loads((HERE.parents[1] / "family_order/bench/pins.json").read_text())
    for key, path in (("inputs",run.PANEL), ("scheduler",HERE / "measure.py"),
                      ("protocol",HERE / "protocol.md"), ("reference_pins",HERE / "references/pins.json")):
        require(pins[key] == run.sha(path), f"{key} hash differs")
    require(pins["inputs"] == vo["panel"] == direct["manifest"] == run.PANEL_SHA, "manifest mismatch")
    require(pins["runner"] == earlier["runner"] and pins["A4"] == earlier["A4"], "runner or A4 mismatch")
    hashes = {arm + "/retained.dylib": vo["outputs"][arm] for arm in
              ("native_q8", "scalar_q8", "coop_native", "coop_scalar")}
    hashes.update({a + "/retained.dylib":direct["outputs"][k] for a,k in
                   (("upstream","serial"), ("upstream_threaded","threaded"))})
    for arm in ("yama", "tifa", "root_cache", "matched"):
        old = "msiqs" if arm == "matched" else arm
        hashes.update({arm + "/" + k.split("/",1)[1]:v for k,v in earlier.items() if k.startswith(old + "/")})
    require(set(pins) == set(hashes) | {"inputs","runner","A4","protocol","scheduler","reference_pins"},
            "unexpected pin list")
    require({k:v for k,v in pins.items() if "/" in k} == hashes, "provider digests differ")
    require(all(len(h) == 64 and int(h,16) >= 0 for h in pins.values()), "malformed SHA-256")
    if check_binaries:
        require(pins == run.mounts()[2], "mounted bytes differ")
    return pins


def audit_phase(phase, original):
    expected = {run.identity(spec):(spec,rs) for spec,rs in run.schedule(phase)}
    indexed = {run.identity(r):r for r in original}
    size = 234 if phase == "warm" else 270
    require(len(indexed) == len(original) == len(expected) == size and indexed.keys() == expected.keys(),
            f"{phase}: missing, repeated or unexpected scheduled block")
    samples, blocks, failures = defaultdict(list), [], []
    populations, statuses = Counter(), Counter()
    for key, (spec, rows) in expected.items():
        rec = indexed[key]
        require(rec["requests"] == [r["n_hex"] for r in rows], f"{key}: changed request order")
        fields = {k:spec[k] for k in ("arm","bits","workers","repeat")}
        calls, errors = run.parse(fields, rows, rec["lines"])
        require(errors == rec["errors"] and len(calls) == rec["valid"], f"{key}: inconsistent recorded verdict")
        if errors or rec["status"] != "0" or len(calls) != len(rows):
            failures.append(dict(key=key, status=rec["status"], errors=errors, diagnostic=rec["diagnostic"]))
            continue
        require(rec["peak_rss_bytes"] > 0 and rec["block_ns"] >= sum(r["wall_ns"] for r in calls),
                f"{key}: invalid process metrics")
        if rec["host_busy_pct"] not in ("", None):
            require(0 <= float(rec["host_busy_pct"]) <= 100, f"{key}: host load out of range")
        cfg = spec["arm"], spec["workers"]
        blocks.append(rec)
        for call in calls:
            populations[call["group"]] += 1
            statuses.update([call["p_status"], call["q_status"]])
            if call["group"] == "balanced":
                call["latency_ns"] = call["wall_ns"] if phase == "warm" else rec["block_ns"]
                if phase == "cold":
                    call["outer_minus_call_ns"] = rec["block_ns"]-call["wall_ns"]
                samples[cfg,call["n_hex"]].append(call)
    if failures:
        errfile = HERE / f"{phase}_audit_failures.json"
        errfile.write_text(json.dumps(failures, indent=2) + "\n")
        raise ValueError(f"{len(failures)} failed {phase} blocks, see {errfile.name}; no complete-case ranking")
    expected_counts = {"balanced":702, "warm":234} if phase == "warm" else {"balanced":270}
    require(dict(populations) == expected_counts, f"{phase}: wrong endpoint counts")
    arms = run.RESIDENT if phase == "warm" else run.COLD
    require(len(samples) == len(arms) * 18, f"{phase}: missing input/arm pair")
    per = {}
    for key, reps in samples.items():
        require(sorted(r["repeat"] for r in reps) == [0,1,2], f"{key}: repeat mismatch")
        cfg,n = key
        row = reps[0]
        per[key] = dict(arm=cfg[0], workers=cfg[1], n_hex=n, bits=row["bits"], seed=row["seed"], index=row["index"],
                        **{k+"_ns":median(r[k+"_ns"] for r in reps) for k in METRICS})
        if phase == "cold":
            per[key]["outer_minus_call_ns"] = median(r["outer_minus_call_ns"] for r in reps)
    load = [float(r["host_busy_pct"]) for r in blocks if r["host_busy_pct"] not in ("",None)]
    audit = dict(blocks=len(blocks), scored=populations["balanced"], warmup=populations["warm"],
                 leaf_statuses=dict(statuses), valid_leaf_decisions=sum(statuses.values()), failed_blocks=0,
                 diagnostics=dict(Counter(r["diagnostic"] for r in blocks)),
                 host_busy_missing=len(blocks)-len(load),
                 host_busy_min_pct=min(load,default=None), host_busy_median_pct=median(load) if load else None,
                 host_busy_max_pct=max(load,default=None))
    return per, blocks, audit


def export_strict(per):
    rows = []
    for (cfg,_),r in per.items():
        if cfg != AUX:
            rows.append({**r, **{m+"_ms":r[m+"_ns"]/1e6 for m in METRICS}})
    require(len(rows) == 216, "incomplete strict warm matrix")
    save("medians.tsv", sorted(rows, key=lambda r:(r["bits"],r["seed"],r["index"],r["workers"],r["arm"])))


def report_phase(phase, per, blocks):
    arms = run.RESIDENT if phase == "warm" else run.COLD
    records = list(per.values())
    labels = {r["n_hex"]:(r["bits"],r["seed"],r["index"]) for r in records}
    summary, ratios, frontier, ranking = [], [], [], []
    for cap in (1,2):
        allowed = [cfg for cfg in arms if cfg != AUX and cfg[1] <= cap]
        for n,(bits,seed,index) in sorted(labels.items()):
            order = sorted(allowed, key=lambda cfg: (per[cfg,n]["latency_ns"],cfg))
            for cfg in order:
                value = per[cfg,n]["latency_ns"]
                ranking.append(dict(phase=phase, cap=cap, bits=bits, seed=seed, index=index, n_hex=n,
                                    rank=1+sum(per[c,n]["latency_ns"] < value for c in order), arm=cfg[0],
                                    workers=cfg[1], latency_ns=value, fastest_ns=per[order[0],n]["latency_ns"]))
    for width in WIDTHS:
        ns = sorted(n for n in labels if width == "pooled" or str(labels[n][0]) == width)
        strata = defaultdict(list)
        for i,n in enumerate(ns):
            strata[labels[n][:2]].append(i)
        require(all(len(g) == 3 for g in strata.values()), "wrong stratum size")
        rng = random.Random(230021)
        draws = [[i for g in sorted(strata) for i in rng.choices(strata[g], k=3)] for _ in range(10000)]
        elapsed, peak, totals, boot = {}, {}, {}, {}
        for cfg in arms:
            times = [per[cfg,n] for n in ns]
            elapsed[cfg] = [x["latency_ns"] for x in times]
            totals[cfg] = sum(elapsed[cfg])
            pool = [b for b in blocks if (b["arm"],b["workers"]) == cfg and
                    (width == "pooled" or str(b["bits"]) == width)]
            peak[cfg] = max(b["peak_rss_bytes"] for b in pool)
            # Compute each arm's bootstrap sums once, pairing all contrasts on the same draws.
            vals = elapsed[cfg]
            boot[cfg] = [sum(vals[i] for i in draw) for draw in draws]
            summary.append(dict(phase=phase, bits=width, arm=cfg[0], workers=cfg[1], auxiliary=int(cfg == AUX),
                                inputs=len(ns), **{m+"_ms":round(mean(r[m+"_ns"] for r in times)/1e6,6) for m in METRICS},
                                outer_minus_call_ms=(round(mean(r["outer_minus_call_ns"] for r in times)/1e6,6)
                                                     if phase == "cold" else ""),
                                peak_rss_bytes=peak[cfg], peak_rss_MiB=round(peak[cfg]/2**20, 4),
                                diagnostic_blocks=sum(b["diagnostic"] != "none" for b in pool)))
        contrasts = set()
        for cfg in arms:
            candidate = ("native_q8",1) if cfg[1] == 1 else ("coop_native",2)
            if cfg != candidate:
                contrasts.add((cfg,candidate))
        for first, second in ((("native_q8",1),("coop_native",2)), (("scalar_q8",1),("coop_scalar",2)),
                              (("root_cache",1),("root_cache",2)), (("yama",1),("yama",2)),
                              (("tifa",1),("tifa",2)), (("upstream",1),AUX), (AUX,("root_cache",2))):
            if first in arms and second in arms:
                contrasts.add((first,second))
        for ref,cfg in sorted(contrasts):
            dist = sorted(x/y for x,y in zip(boot[ref],boot[cfg]))
            ratios.append(dict(phase=phase, bits=width, ref=ref[0], ref_workers=ref[1], candidate=cfg[0],
                               workers=cfg[1], includes_auxiliary=int(AUX in (ref,cfg)), inputs=len(ns),
                               quicker=sum(y < x for x,y in zip(elapsed[ref],elapsed[cfg])),
                               ratio=round(totals[ref]/totals[cfg],6), lo95=round(dist[249],6), hi95=round(dist[9749],6)))
        for cap in (1,2):
            for limit in (16,24,32,48,64):
                eligible = [c for c in arms if c != AUX and c[1] <= cap and peak[c] <= limit*2**20]
                best = min(eligible, key=lambda c:(totals[c],c)) if eligible else None
                frontier.append(dict(phase=phase, bits=width, thread_cap=cap, rss_cap_MiB=limit,
                                     eligible=len(eligible), arm=best[0] if best else "", workers=best[1] if best else "",
                                     latency_ms=round(totals[best]/len(ns)/1e6,6) if best else "",
                                     peak_rss_bytes=peak[best] if best else ""))
    return summary, ratios, frontier, ranking


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--warm-medians", action="store_true", help="publish strict resident medians once warm collection is complete")
    args.add_argument("--check-binaries", action="store_true", help="also verify every local mounted production binary")
    options = args.parse_args()
    audit_pins(options.check_binaries)
    receipts = run.read_records()
    require(all(r["phase"] in ("warm","cold") for r in receipts), "unknown phase")
    tables = [[],[],[],[]]
    audits = {}
    for phase in (("warm",) if options.warm_medians else ("warm","cold")):
        per, blocks, audits[phase] = audit_phase(phase, [r for r in receipts if r["phase"] == phase])
        if phase == "warm":
            export_strict(per)
        if options.warm_medians:
            print("Verified all 234 resident blocks and emitted 216 strict arm/input medians.")
            return
        for dest,rows in zip(tables, report_phase(phase,per,blocks)):
            dest.extend(rows)
    for name, rows in zip(("summary.tsv","ratios.tsv","memory_frontier.tsv","input_ranks.tsv"),tables):
        save(name,rows)
    audit = dict(receipts_sha256=run.sha(run.ARCHIVE), endpoints=sum(v["scored"]+v["warmup"] for v in audits.values()),
                 valid_leaf_decisions=sum(v["valid_leaf_decisions"] for v in audits.values()), phases=audits,
                 cpu_metric="Per-request process CPU including every solver thread. Full startup/exit CPU was not recorded.",
                 cold_latency="Outer wall includes launch, termination, host load capture and wait4 polling at 5 ms intervals.")
    (HERE / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(json.dumps({k:audit[k] for k in ("endpoints","valid_leaf_decisions","receipts_sha256")}))


if __name__ == "__main__":
    main()
