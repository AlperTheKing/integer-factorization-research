"""Replay the earlier 108-degree probe before each of two recorded Brent budgets."""
from collections import defaultdict
import csv
import gzip
from hashlib import sha256
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "power_sequence"
ARMS = ("broad_full", "brent", "brent8k", "broad_full_brent")


def read(path):
    with (gzip.open(path, "rt") if path.suffix == ".gz" else path.open()) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def project(panel):
    inputs = {r["id"]: r for r in read(OLD / f"{panel}_inputs.tsv.gz") if r["role"] == "formal"}
    obs = defaultdict(dict)
    seeds = {}
    for r in read(OLD / f"{panel}_blocks.tsv"):
        if r["method"] in ARMS:
            key = (r["cap"], r["rotation"], r["method"])
            assert key not in seeds
            seeds[key] = int(r["brent_seed"])
    for r in read(OLD / f"{panel}_calls.tsv.gz"):
        if r["role"] != "formal" or r["method"] not in ARMS:
            continue
        ident, cap, rot, method = (r[k] for k in ("id", "cap", "rotation", "method"))
        case = inputs[ident]
        assert r["output_sha256"] == sha256(case["factors"].encode()).hexdigest()
        assert int(r["calls"]) == len(case["factors"].split(","))
        assert method not in obs[ident, cap, rot]
        obs[ident, cap, rot][method] = tuple(int(r[k]) for k in ("wall_ns", "search_ns", "attempt")) + (
            int(r["divisor_hex"], 16), seeds[cap, rot, method])
    assert len(inputs) == 72 and len(obs) == 72 * 2 * 3
    grouped = defaultdict(list)
    for (ident, cap, rot), recorded in obs.items():
        assert set(recorded) == set(ARMS)
        image, short, wide, actual = (recorded[m] for m in ARMS)
        assert len({arm[4] for arm in recorded.values()}) == 1
        assert len({arm[2] for arm in recorded.values()}) == 1
        assert actual[3] == (image[3] or short[3])
        hit = bool(image[3])
        def estimate(fallback):
            return image[0] if hit else image[1] + fallback[0]
        grouped[ident, cap].append(dict(wide=wide[0], observed_short=actual[0],
            predicted_wide=estimate(wide), predicted_short=estimate(short),
            hit=int(hit), bypass=1-image[2], rotation=int(rot)))
    families = sorted({case["family"] for case in inputs.values()})
    for fam in [*families, "equal-family-mixture"]:
        formal = [c for c in inputs.values() if fam == "equal-family-mixture" or c["family"] == fam]
        for cap in ("1", "2"):
            groups = [grouped[c["id"], cap] for c in formal]
            assert all(sorted(r["rotation"] for r in g) == [0, 1, 2] for g in groups)
            assert all(len({(r["hit"], r["bypass"]) for r in g}) == 1 for g in groups)
            series = {m: [median(r[m] for r in g) for g in groups]
                      for m in ("wide", "observed_short", "predicted_wide", "predicted_short")}
            costs = {k: mean(v) / 1000 for k, v in series.items()}
            actual = costs["observed_short"]
            pred = costs["predicted_short"]
            errors = [100 * abs(a-b) / b for a,b in zip(series["predicted_short"],
                                                        series["observed_short"],strict=True)]
            row = dict(panel=panel, cap=cap, family=fam, inputs=len(groups),
                       image_hit_inputs=sum(g[0]["hit"] for g in groups),
                       bypass_inputs=sum(g[0]["bypass"] for g in groups))
            row.update({k + "_us": round(v, 5) for k,v in costs.items()})
            row.update(predicted_wide_gain_vs_wide=round(costs["wide"]/costs["predicted_wide"],6),
                       predicted_wide_gain_vs_actual_short=round(actual/costs["predicted_wide"],6),
                       short_model_error_pct=round(100*(pred-actual)/actual,5),
                       median_abs_short_error_per_input_pct=round(median(errors),5),
                       max_abs_short_error_per_input_pct=round(max(errors),5))
            yield row


if __name__ == "__main__":
    result = [r for panel in "ef" for r in project(panel)]
    with (HERE / "wide_projection.tsv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=result[0].keys(), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(result)
