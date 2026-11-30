"""Audit full outputs, paired ratios, and additive interaction of the four services."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from statistics import median, mean

from cross_study import ARMS, HERE, LIMIT, PIN, cases, design, digest, order, path, read_rows, save_rows
from compare_results import interval_sets


def interaction(t):
    return t["ecm_q9"] - t["ecm_paired"] - t["stock_q9"] + t["stock_paired"]


def analyze():
    group = cases()
    assert json.loads(PIN.read_text()) == design()
    raw = defaultdict(list)
    status = Counter()
    checks = fallbacks = 0
    for rot in range(4):
        for slot, (r, (i, a)) in enumerate(zip(read_rows(path(rot)), order(group, rot), strict=True)):
            assert (r["id"], r["arm"], int(r["rot"]), int(r["slot"])) == (i, a, rot, slot)
            status[r["status"]] += 1
            if r["status"] == "ok":
                assert r["vector"] == group[i]["factors"] and 0 < int(r["native_ns"]) <= int(r["external_ns"])
                assert int(r["a4_calls"]) == len(r["vector"].split(","))
                checks += int(r["a4_calls"])
                fallbacks += int(r["fallbacks"])
            elif r["status"] == "timeout":
                assert int(r["external_ns"]) == LIMIT
            else:
                assert r["status"] == "failure" and r["error"] != "-"
            raw[i, a].append(r)
    cells = {}
    for key, rows in raw.items():
        slots = [int(r["slot"]) % len(ARMS) for r in rows]
        assert len(slots) == 4 and slots[0] + slots[1] == slots[2] + slots[3] == len(ARMS) - 1
        s = Counter(r["status"] for r in rows)
        cell = dict(id=key[0], arm=key[1], ok=s["ok"], timeout=s["timeout"], failure=s["failure"])
        if not s["failure"]:
            cell["capped"] = median(int(r["external_ns"]) for r in rows)
            cell["upper"] = median(int(r["external_ns"]) if r["status"] == "ok" else float("inf") for r in rows)
        if s["ok"] == 4:
            cell["wall"] = cell["capped"]
            cell["cold"] = median(int(r["external_ns"]) + int(r["launch_warm_ns"]) for r in rows)
            cell["cpu"] = median(int(r["cpu_ns"]) for r in rows)
            cell["peak"] = max(int(r["peak_bytes"]) for r in rows)
        cells[key] = cell
    summaries, ratios, interactions = [], [], []
    assert len(cells) == len(group) * len(ARMS)
    for tags in (("aa",), ("ab",), ("ac",), ("ad",), ("aa", "ab"), ("ac", "ad")):
        ids = sorted(i for i in group if group[i]["panel"] in tags)
        label = "+".join(tags)
        times = {}
        for a in ARMS:
            rr = [cells[i, a] for i in ids]
            row = dict(panels=label, arm=a, inputs=len(ids), ok=sum(v["ok"] for v in rr),
                       timeout=sum(v["timeout"] for v in rr), failure=sum(v["failure"] for v in rr))
            for metric in ("capped", "upper", "wall", "cold", "cpu"):
                row[metric + "_ms"] = mean(c[metric] for c in rr) / 1e6 if all(metric in c for c in rr) else "NA"
            row["peak_MiB"] = max(c["peak"] for c in rr) / 2**20 if all("peak" in c for c in rr) else "NA"
            if row["ok"] == 4 * len(ids):
                times[a] = {i: cells[i, a]["wall"] for i in ids}
            summaries.append(row)
        sums = {a: sum(t.values()) for a, t in times.items()}
        boot = [{a: sum(x[i] for i in draws) for a, x in times.items()} for draws in interval_sets(ids)]
        for a, b in combinations(times, 2):
            samples = sorted(s[a] / s[b] for s in boot)
            loo = [(sums[a]-times[a][i]) / (sums[b]-times[b][i]) for i in ids]
            ratios.append(dict(panels=label, reference=a, candidate=b, ratio=sums[a]/sums[b], lo95=samples[124],
                               hi95=samples[4874], wins=sum(times[a][i]>times[b][i] for i in ids),
                               drop_one_min=min(loo), drop_one_max=max(loo)))
        if all(a in times for a in ("stock_paired", "stock_q9", "ecm_paired", "ecm_q9")):
            denom = len(ids) * 1e6
            v = sorted(interaction(s) / denom for s in boot)
            interactions.append(dict(panels=label, ms=interaction(sums)/denom, lo95=v[124], hi95=v[4874]))
    for k, rows in (("summary",summaries),("ratios",ratios),("interaction",interactions)):
        if rows:
            save_rows(HERE / f"cross_{k}.tsv", rows)
    receipt = dict(inputs=len(group), states=status, A4=checks, PARI_fallbacks=fallbacks,
                   sha256={p.name:digest(p) for p in (PIN, *(path(rot) for rot in range(4)))})
    (HERE / "cross_audit.json").write_text(json.dumps(receipt, indent=2)+"\n")
    print(receipt)


if __name__ == "__main__":
    analyze()
