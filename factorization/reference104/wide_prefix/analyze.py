"""Analyze paired complete calls, bounded-prefix policies and input-population mixtures."""
import argparse
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mainline_moment.analyze import interval, read, rounded, write

POLICIES = ("pm1", "one", "full", "cado_fixed", "cado")
CONTROLS = ("none", "general_tifa", "signed_tifa", "signed_main")
REFS = {1: (*CONTROLS, "flint", "pari"), 2: CONTROLS}
ARMS = {1: (*POLICIES, *REFS[1]), 2: (*POLICIES, *REFS[2], "stock_extra")}
GROUPS = ("balanced", "third", "quarter")
REPS = (0, 1, 2)
ORACLE = "oracle_per_input"


def collect(directory, arms_by_cap=ARMS, panel_file="inputs.tsv", prefix=""):
    rows = read(directory/panel_file)
    labels = {r["n_hex"]: r for r in rows}
    assert len(labels) == len(rows)
    panel = {n:r for n,r in labels.items() if r["group"] != "warm"}
    assert all(r["group"] in GROUPS for r in panel.values())
    seen = {}
    failed = set()
    for r in read(directory/(prefix+"calls.tsv.gz")):
        w, k, n, a = int(r["workers"]), int(r["repeat"]), r["n_hex"], r["arm"]
        key = (w, a, n, k)
        assert a in arms_by_cap[w] and k in REPS and key not in seen
        assert all(r[c] == panel[n][c] for c in ("seed", "bits", "group", "p_hex", "q_hex"))
        assert int(r["p_hex"], 16)*int(r["q_hex"], 16) == int(n, 16)
        assert r["p_status"] in ("1", "2") and r["q_status"] in ("1", "2")
        seen[key] = int(r["wall_ns"]), int(r["cpu_ns"])
        assert seen[key][0] > 0 and seen[key][1] >= 0
    for r in read(directory/(prefix+"failures.tsv")):
        w, k, n, a = int(r["workers"]), int(r["repeat"]), r["n_hex"], r["arm"]
        assert a in arms_by_cap[w] and k in REPS and r["bits"] == labels[n]["bits"]
        if int(r["warm"]):
            assert labels[n]["group"] == "warm"
            continue
        key = (w, a, n, k)
        assert key not in seen and key not in failed
        failed.add(key)
    expected = {(w,a,n,k) for w,arms in arms_by_cap.items() for a,n,k in product(arms,panel,REPS)}
    if seen.keys() | failed != expected:
        raise ValueError("Incomplete or unexpected measurement matrix")
    med = {}
    for w, arms in arms_by_cap.items():
        for a,n in product(arms, panel):
            vals = [seen[w,a,n,k] for k in REPS if (w,a,n,k) in seen]
            if len(vals) == len(REPS):
                med[w,a,n] = tuple(median(t)/1e6 for t in zip(*vals))
    return panel, seen, med


def cell_draws(panel, med, workers, rounds, arms_by_cap=ARMS):
    cells = defaultdict(list)
    for n,r in panel.items():
        cells[r["seed"],r["bits"],r["group"]].append(n)
    samples = {}
    for cell, ids in sorted(cells.items()):
        rng = Random("/".join(("wide-prefix-1251337", *cell)))
        # Index zero is the actual sample. The same input draws occur in all arms and caps.
        indices = [list(range(len(ids)))] + [rng.choices(range(len(ids)),k=len(ids))
                                              for _ in range(rounds)]
        series = {a:[med[workers,a,n][0] for n in ids] for a in arms_by_cap[workers]
                  if all((workers,a,n) in med for n in ids)}
        per_input = [[med[workers,a,n][0] for a in arms_by_cap[workers]
                      if a != "stock_extra" and (workers,a,n) in med] for n in ids]
        if all(per_input):
            series[ORACLE] = [min(x) for x in per_input]
        samples[cell] = {a:[sum(values[i] for i in draw) for draw in indices]
                         for a,values in series.items()}
    return cells, samples


def aggregate(keys, samples):
    # Keep an arm only when every selected input has three complete verified calls.
    common = set.intersection(*(set(samples[k]) for k in keys))
    return {a:list(map(sum,zip(*(samples[k][a] for k in keys)))) for a in common}


def comparison(base, cand, refs, values, count, role):
    eligible = [a for a in refs if a in values]
    winner = min(eligible,key=lambda a:(values[a][0],a)) if eligible else None
    ratios = []
    selected = []
    if winner and cand in values:
        ratios = [b/c for b,c in zip(values[winner],values[cand])]
        selected = [min(v)/c for v,c in zip(zip(*(values[a] for a in eligible)),values[cand])]
    lo,hi = interval(ratios[1:]) if ratios else (None,None)
    sel_lo,sel_hi = interval(selected[1:]) if selected else (None,None)
    return dict(**base,arm=cand,comparison=role,reference=winner or "NA",
                incomplete_refs=",".join(sorted(set(refs)-set(eligible))),
                cases=count,candidate_ms=rounded(values[cand][0]/count if cand in values else None),
                reference_ms=rounded(values[winner][0]/count if winner else None),
                ref_over_candidate=rounded(ratios[0] if ratios else None),
                lo95=rounded(lo),hi95=rounded(hi),
                bootstrap_reselect_lo95=rounded(sel_lo),bootstrap_reselect_hi95=rounded(sel_hi))


def width_choice(keys, samples, refs):
    by_width = defaultdict(list)
    for k in keys:
        by_width[k[1]].append(k)
    names = []
    totals = []
    incomplete = []
    for b,cellkeys in sorted(by_width.items()):
        v = aggregate(cellkeys, samples)
        available = [a for a in refs if a in v]
        incomplete.extend(b+"="+a for a in refs if a not in v)
        if not available:
            return None
        winner = min(available,key=lambda a:(v[a][0],a))
        names.append(b+"="+winner)
        totals.append((v[winner], [min(vals) for vals in zip(*(v[a] for a in available))]))
    sums = [list(map(sum,zip(*vectors))) for vectors in zip(*totals)]
    return ",".join(names), ",".join(incomplete), sums


def compare_width_choice(base, cand, sums, count, role, width):
    values = dict(sums)
    names,missing = "NA","width_chosen"
    if width:
        names,missing,(values["width_chosen"],values["width_reselected"]) = width
    row = comparison(base,cand,["width_chosen"],values,count,role)
    resel = comparison(base,cand,["width_reselected"],values,count,role)
    row.update(reference=names,incomplete_refs=missing,bootstrap_reselect_lo95=resel["lo95"],
               bootstrap_reselect_hi95=resel["hi95"])
    return row


def compare_scope(base, keys, samples, count):
    w = base["workers"]
    strict = [a for a in ARMS[w] if a!="stock_extra"]
    sums = aggregate(keys, samples)
    rows = []
    for a in POLICIES:
        rows.append(comparison(base,a,["none"],sums,count,"same_router_no_prefix"))
    rows.append(comparison(base,"cado",["cado_fixed"],sums,count,"change_lucas_trace"))
    rows.append(comparison(base,"cado",["full"],sums,count,"directed_vs_full_tifa_prefix"))
    for a in ("full","cado"):
        for ref in REFS[w]:
            if ref != "none":
                rows.append(comparison(base,a,[ref],sums,count,"direct_control"))
        rows.append(comparison(base,a,REFS[w],sums,count,"fastest_fixed_control"))
        rows.append(comparison(base,a,[x for x in strict if x!=a],sums,count,
                               "fastest_other_strict_arm"))
        if w == 2:
            rows.append(comparison(base,a,["stock_extra"],sums,count,"extra_coordinator"))
    rows.append(comparison(base,ORACLE,strict,sums,count,"best_strict_fixed_over_per_input_oracle"))
    width = width_choice(keys,samples,REFS[w])
    width_plans = [(a, "fastest_width_specific_control",width) for a in ("full","cado","none")]
    width_plans.extend((a, "fastest_other_width_specific_strict_arm",
                        width_choice(keys,samples,[x for x in strict if x!=a])) for a in ("full","cado"))
    for a,role,width in width_plans:
        rows.append(compare_width_choice(base,a,sums,count,role,width))
    return rows


def scope_rows(cells, samples, panel, seen, med, w, arms_by_cap=ARMS, compare=compare_scope):
    summaries, ratios = [], []
    seeds = sorted({r["seed"] for r in panel.values()}) + ["both"]
    widths = sorted({r["bits"] for r in panel.values()}) + ["all"]
    for seed,bits,group in product(seeds,widths,(*GROUPS,"mixture")):
        keys = [k for k in cells if (seed=="both" or seed==k[0]) and
                (bits=="all" or bits==k[1]) and (group=="mixture" or group==k[2])]
        ids = [n for k in keys for n in cells[k]]
        base = dict(seed=seed,bits=bits,group=group,workers=w)
        for a in arms_by_cap[w]:
            complete = [med[w,a,n] for n in ids if (w,a,n) in med]
            valid = sum((w,a,n,k) in seen for n,k in product(ids,REPS))
            wall,cpu = (map(mean,zip(*complete)) if len(complete)==len(ids) else (None,None))
            summaries.append(dict(**base,arm=a,cases=len(ids),complete=len(complete),
                             valid_calls=valid,expected_calls=len(REPS)*len(ids),
                             wall_ms=rounded(wall),cpu_ms=rounded(cpu),
                             process_cpu_over_wall=rounded(cpu/wall if wall else None)))
        ratios.extend(compare(base,keys,samples,len(ids)))
    return summaries, ratios


def mixtures(summary):
    costs = defaultdict(dict)
    for r in summary:
        if r["group"] in GROUPS and r["wall_ms"] != "NA":
            costs[r["seed"],r["bits"],r["workers"],r["arm"]][r["group"]] = float(r["wall_ms"])
    result = []
    for (seed,bits,w,a), row in sorted(costs.items()):
        if a not in ("full","cado","cado_fixed") or any(g not in row for g in GROUPS):
            continue
        for ref in REFS[w]:
            control = costs.get((seed,bits,w,ref),{})
            if any(g not in control for g in GROUPS):
                continue
            bal,third,quarter = [row[g]-control[g] for g in GROUPS]
            for rate in (0,.25,.5,.75,1):
                # x is the total asymmetric share, rate is quarter/(third+quarter).
                asym = (1-rate)*third + rate*quarter
                root = bal/(bal-asym) if bal!=asym else None
                if bal==asym==0:
                    faster = "tie"
                elif max(bal,asym)<=0:
                    faster = "all_except_ties"
                elif min(bal,asym)>=0:
                    faster = "none"
                else:
                    faster = "above" if bal>0 else "below"
                result.append(dict(seed=seed,bits=bits,workers=w,arm=a,reference=ref,
                    balanced_delta_ms=rounded(bal),third_delta_ms=rounded(third),
                    quarter_delta_ms=rounded(quarter),quarter_among_asymmetric=rate,
                    asymmetric_share_tie=rounded(root if root is not None and 0<=root<=1 else None),
                    candidate_faster_region=faster))
    return result


def resources(directory, arms_by_cap=ARMS, prefix=""):
    buckets = defaultdict(list)
    for r in read(directory/(prefix+"blocks.tsv")):
        w,a = int(r["workers"]),r["arm"]
        assert a in arms_by_cap[w] and int(r["repeat"]) in REPS
        assert 0<=int(r["returned"])<=int(r["requested"])
        for b in (r["bits"],"all"):
            buckets[w,a,b].append(r)
    rows = []
    for (w,a,b), data in sorted(buckets.items()):
        original = [r for r in data if not int(r["retry"])]
        rss = [int(r["peak_rss_bytes"])/2**20 for r in original]
        busy = [float(r["busy_pct"]) for r in original if r["busy_pct"]]
        rows.append(dict(workers=w,bits=b,arm=a,blocks=len(original),retries=len(data)-len(original),
                    nonzero_status=sum(r["status"]!="0" for r in original),
                    requested=sum(int(r["requested"]) for r in original),
                    returned=sum(int(r["returned"]) for r in original),
                    median_block_peak_mib=rounded(median(rss)),
                    max_block_peak_mib=rounded(max(int(r["peak_rss_bytes"]) for r in data)/2**20),
                    busy_samples=len(busy),mean_original_busy_pct=rounded(mean(busy) if busy else None)))
    return rows


def stage_economics(directory, panel, med):
    stages = {}
    for r in read(directory/"stage_calls.tsv"):
        n,w = r["n_hex"],int(r["workers"])
        assert n in panel and (n,w) not in stages
        assert all(r[k]==panel[n][k] for k in ("seed","group","bits","p_hex","q_hex"))
        flags = {}
        for a,source in (("full","tifa"),("cado_fixed","fixed"),("cado","directed")):
            st = int(r[source])
            if st:
                assert r[source+"_pair"] == ",".join((r["p_hex"],r["q_hex"]))
            flags[a] = bool(st)
        flags["pm1"] = int(r["tifa"]) in (1,2,3)
        stages[n,w] = flags
    assert len(stages)==len(panel)*2
    bins = defaultdict(list)
    for (n,w), flags in stages.items():
        r = panel[n]
        for s,b,g in product((r["seed"],"both"),(r["bits"],"all"),(r["group"],"mixture")):
            for a,hit in flags.items():
                bins[s,b,g,w,a].append((n,hit))
    rows = []
    for (s,b,g,w,a),cases in sorted(bins.items()):
        complete = all((w,c,n) in med for n,_ in cases for c in ("none",a))
        hits = [n for n,hit in cases if hit]
        misses = [n for n,hit in cases if not hit]
        saved = overhead = budget = net = None
        if complete:
            saved = sum(med[w,"none",n][0]-med[w,a,n][0] for n in hits)
            overhead = sum(med[w,a,n][0]-med[w,"none",n][0] for n in misses)
            budget = sum(med[w,"none",n][0] for n in hits) / len(cases)
            net = (saved-overhead)/len(cases)
        rows.append(dict(seed=s,bits=b,group=g,workers=w,arm=a,cases=len(cases),
                         stage_hits=len(hits),stage_misses=len(misses),complete=int(complete),
                         mean_saving_on_hits_ms=rounded(saved/len(hits) if hits and complete else None),
                         mean_extra_on_misses_ms=rounded(overhead/len(misses) if misses and complete else None),
                         net_mean_saving_ms=rounded(net),gross_hit_budget_per_input_ms=rounded(budget)))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dir",type=Path,default=HERE)
    p.add_argument("--out",type=Path)
    p.add_argument("--bootstrap",type=int,default=1999)
    args = p.parse_args()
    if args.bootstrap < 40:
        p.error("at least 40 bootstrap draws are required")
    dest = args.out or args.dir
    dest.mkdir(exist_ok=True,parents=True)
    panel,seen,med = collect(args.dir)
    summary, ratios = [], []
    for w in ARMS:
        cells,samples = cell_draws(panel,med,w,args.bootstrap)
        counts = Counter((seed,bits) for seed,bits,_ in cells)
        assert all(v==len(GROUPS) for v in counts.values()) and len({len(x) for x in cells.values()})==1
        r,s = scope_rows(cells,samples,panel,seen,med,w)
        summary.extend(r)
        ratios.extend(s)
    write(dest/"summary.tsv",summary)
    write(dest/"ratios.tsv",ratios)
    write(dest/"mixture.tsv",mixtures(summary))
    write(dest/"resources.tsv",resources(args.dir))
    if (args.dir/"stage_calls.tsv").exists():
        write(dest/"stage_economics.tsv",stage_economics(args.dir,panel,med))
    print(f"{len(panel)} inputs, {len(seen)} verified complete calls, {len(summary)} summary rows, {len(ratios)} comparisons")


if __name__ == "__main__":
    main()
