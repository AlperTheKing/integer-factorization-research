"""Check the measurement matrix and compare input-level complete latencies."""
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dyadic_family"))
from measure import read, save
from report import paired


def summarize(source, prefix, candidates, references, coverage_arms, input_name="inputs.tsv"):
    panel = {r["n_hex"]: r for r in read(HERE/input_name) if r["group"]!="warm"}
    groups = defaultdict(list)
    elapsed, processor = defaultdict(dict), defaultdict(dict)
    cases = read(source)
    for r in cases:
        n = r["n_hex"]
        label = panel[n]
        assert all(r[key] == label[key] for key in ("bits","seed","p_hex","q_hex","group"))
        assert int(r["p_hex"],16)*int(r["q_hex"],16)==int(n,16)
        assert all(r[key] in ("1","2") for key in ("p_status","q_status"))
        w, arm, rep = int(r["workers"]), r["arm"], int(r["repeat"])
        assert rep not in elapsed[w,arm,n] and arm in coverage_arms[w]
        elapsed[w,arm,n][rep] = int(r["wall_ns"])/1000
        processor[w,arm,n][rep] = int(r["cpu_ns"])/1000
    for n, r in panel.items():
        for seed in (r["seed"], "both"):
            for wide in (r["bits"], "all"):
                groups[seed, wide, r["group"]].append(n)
    results, ratios = [], []
    for workers in (1,2):
        v = {(arm,n): median(values.values()) for (w,arm,n),values in elapsed.items()
             if w == workers and set(values) == {0,1,2}}
        cpu = {(arm,n): median(values.values()) for (w,arm,n),values in processor.items()
               if w == workers and set(values) == {0,1,2}}
        for (seed, bits, kind), ids in sorted(groups.items()):
            common = dict(seed=seed, bits=bits, group=kind, workers=workers)
            shapes = {n:(int(panel[n]["bits"]),panel[n]["seed"]) for n in ids}
            costs = {}
            for arm in sorted(coverage_arms[workers]):
                complete = [n for n in ids if (arm,n) in v]
                if len(complete) == len(ids):
                    costs[arm] = mean(v[arm,n] for n in ids)
                results.append(dict(**common, arm=arm, expected=len(ids), complete=len(complete),
                                    wall_us=f"{costs[arm]:.3f}" if arm in costs else "NA",
                                    cpu_us=f"{mean(cpu[arm,n] for n in ids):.3f}" if arm in costs else "NA"))
            controls = sorted(set(costs).intersection(references[workers]))
            for arm, matched in candidates.items():
                eligible = [name for name in controls if name != arm]
                if arm not in costs or matched not in costs or not eligible:
                    continue
                comps = [("matched",matched), ("fastest_fixed",min(eligible,key=costs.get))]
                if arm=="balanced3" and "balanced1" in costs:
                    comps.append(("positive_scale","balanced1"))
                for role, ref in comps:
                    speed, lo, hi = paired(ids, shapes, v, ref, arm)
                    ratios.append(dict(**common, arm=arm, comparison=role, reference=ref, n=len(ids),
                                       control_us=f"{costs[ref]:.3f}", candidate_us=f"{costs[arm]:.3f}",
                                       speed_ratio=f"{speed:.5f}", lo95=f"{lo:.5f}", hi95=f"{hi:.5f}"))
    save(HERE/(prefix+"summary.tsv"), list(results[0]), results)
    save(HERE/(prefix+"ratios.tsv"), list(ratios[0]), ratios)
    print(len(cases), "checked complete calls,", len(results), "coverage rows,", len(ratios), "paired comparisons")


def main():
    controls = {w:{"stock","general0","balanced0","msiqs","flint","qsieve"} for w in (1,2)}
    controls[1].add("pari")
    candidates = {"balanced3":"balanced0", "general3":"general0"}
    arms = {w: names | set(candidates) | {"balanced1"} for w,names in controls.items()}
    summarize(HERE/"calls.tsv.gz", "", candidates, controls, arms)
    if (HERE/"moment-calls.tsv.gz").exists():
        controls = {w:{"balanced0","balanced3","msiqs","yama_siqs","yama_auto"} for w in (1,2)}
        candidates = {"balanced3":"balanced0", "moment":"balanced3"}
        arms = {w: names | set(candidates) for w,names in controls.items()}
        summarize(HERE/"moment-calls.tsv.gz", "moment-", candidates, controls, arms, "moment-inputs.tsv")


if __name__ == "__main__":
    main()
