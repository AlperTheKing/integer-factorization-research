"""Independently recheck the raw upstream comparison and its input-paired ratios."""
import csv
import gzip
import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
TRANSFER = HERE.parents[1] / "family_order/transfer"
sys.path.insert(0, str(HERE.parents[2] / "reference104/early_square"))
from confirm import parse

ARMS = ("native_q8", "upstream_serial")


def write(name, rows):
    with (HERE / name).open("w") as stream:
        writer = csv.DictWriter(stream, rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    with (TRANSFER / "inputs.tsv").open() as stream:
        panel = {r["n_hex"]:r for r in csv.DictReader(stream, delimiter="\t")}
    with gzip.open(HERE / "receipts.jsonl.gz", "rt") as stream:
        receipts = [json.loads(line) for line in stream]
    assert len(receipts) == 36
    values, orders = defaultdict(list), defaultdict(list)
    blocks, calls = [], []
    for receipt in receipts:
        block = {key:receipt[key] for key in ("repeat", "workers", "bits", "arm")}
        assert receipt["status"] == "0" and receipt["arm"] in ARMS and receipt["workers"] == 1
        order = [panel[n] for n in receipt["requests"]]
        assert [r["group"] for r in order] == ["warm", "balanced", "balanced", "balanced"]
        assert all(r["seed"] == receipt["seed"] and int(r["bits"]) == receipt["bits"] for r in order)
        obs, errors = parse(block, order, receipt["lines"])
        assert not errors and len(obs) == 4
        orders[receipt["repeat"], receipt["bits"], receipt["seed"]].append((receipt["arm"], receipt["requests"]))
        blocks.append({k:v for k,v in receipt.items() if k not in ("lines", "requests")})
        for r in obs:
            calls.append(r)
            values[r["n_hex"], r["arm"]].append(r)
    assert len(orders) == 18
    assert all({arm for arm,_ in pair} == set(ARMS) and pair[0][1] == pair[1][1] for pair in orders.values())
    assert len(values) == 48 and all(sorted(r["repeat"] for r in v) == [0,1,2] for v in values.values())
    assert sum(r["group"] == "balanced" for r in calls) == 108
    assert sum(r["group"] == "warm" for r in calls) == 36
    write("blocks.tsv", blocks)
    metrics = ("wall", "cpu", "factor", "a4")
    per_input = {key:{m:median(r[m + "_ns"] for r in rs) / 1e6 for m in metrics} for key,rs in values.items()}
    summary, ratios = [], []
    for width in ("pooled", "198", "200", "206"):
        ids = sorted(n for n,r in panel.items() if r["group"] == "balanced" and (width == "pooled" or width == r["bits"]))
        grouped = defaultdict(list)
        for n in ids:
            grouped[panel[n]["bits"], panel[n]["seed"]].append(n)
        assert all(len(group) == 3 for group in grouped.values())
        for arm in ARMS:
            current = [b for b in blocks if b["arm"] == arm and (width == "pooled" or str(b["bits"]) == width)]
            summary.append(dict(bits=width, arm=arm, inputs=len(ids),
                                **{m+"_ms":round(mean(per_input[n,arm][m] for n in ids), 6) for m in metrics},
                                max_rss_MiB=round(max(r["peak_rss_bytes"] for r in current)/2**20, 3)))
        vo, direct = ({n:per_input[n,arm]["wall"] for n in ids} for arm in ARMS)
        def ratio(ns):
            return sum(direct[n] for n in ns) / sum(vo[n] for n in ns)
        rng = random.Random(673803)
        draws = sorted(ratio([n for group in sorted(grouped) for n in rng.choices(grouped[group], k=3)])
                       for _ in range(10000))
        ratios.append(dict(bits=width, inputs=len(ids), vo_quicker=sum(vo[n]<direct[n] for n in ids),
                           upstream_over_vo=round(ratio(ids), 6), lo95=round(draws[249], 6), hi95=round(draws[9749], 6)))
    write("summary.tsv", summary)
    write("ratios.tsv", ratios)
    print(f"Verified {len(calls)} endpoints, {2*len(calls)} factor statuses, {len(blocks)} blocks.")


if __name__ == "__main__":
    main()
