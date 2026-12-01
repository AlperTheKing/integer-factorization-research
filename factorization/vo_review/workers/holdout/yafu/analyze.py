"""Verify all original output lines and compare paired per-product medians."""
import csv
from collections import defaultdict
import gzip
import json
import random
from statistics import mean, median

from compare import ARCHIVE, CONFIGS, HERE, fixtures, parse, schedule


def table(name, rows):
    with (HERE/name).open("w") as f:
        writer = csv.DictWriter(f, list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    with gzip.open(ARCHIVE, "rt") as f:
        records = [json.loads(s) for s in f]
    planned = list(schedule())
    assert len(records) == len(planned) == 72
    results = defaultdict(list)
    blocks = []
    for item, (block, seed, rows) in zip(records, planned):
        assert all(item[k] == v for k,v in block.items()) and item["seed"] == seed
        assert item["requests"] == [r["n_hex"] for r in rows]
        calls, errors = parse(block, rows, item["lines"])
        assert len(calls) == item["valid"] == 4 and item["status"] == "0" and errors == item["errors"] == []
        assert all(not filename.startswith("siqs.dat") for filename in item["files"])
        blocks.append({k:item[k] for k in ("repeat","bits","seed","arm","workers","valid","status",
                                           "block_ns","peak_rss_bytes","host_busy_pct","diagnostic","files")})
        for r in calls:
            results[r["n_hex"],r["arm"],r["workers"]].append(r)
    assert len(results) == 96 and all(sorted(r["repeat"] for r in group)==[0,1,2] for group in results.values())
    table("blocks.tsv",blocks)
    panel = {r["n_hex"]:r for r in fixtures() if r["group"]=="balanced"}
    per = []
    data = {}
    for (n,arm,cap),group in sorted(results.items()):
        if n not in panel:
            continue
        metrics = {key:median(r[key+"_ns"] for r in group)/1e6 for key in ("wall","cpu","factor","a4")}
        data[n,arm,cap] = metrics
        per.append(dict(n_hex=n,bits=panel[n]["bits"],seed=panel[n]["seed"],arm=arm,workers=cap,
                        **{key+"_ms":round(val,6) for key,val in metrics.items()}))
    table("medians.tsv",per)
    summary, ratios = [], []
    for width in ("pooled","198","200","206"):
        ids = sorted(n for n,r in panel.items() if width=="pooled" or r["bits"]==width)
        strata = defaultdict(list)
        for n in ids:
            strata[panel[n]["bits"],panel[n]["seed"]].append(n)
        assert all(len(g)==3 for g in strata.values())
        rng = random.Random(9421501)
        draws = [[n for key in sorted(strata) for n in rng.choices(strata[key],k=3)] for _ in range(5000)]
        for arm,cap in CONFIGS:
            blocks_here = [b for b in blocks if b["arm"]==arm and b["workers"]==cap and (width=="pooled" or str(b["bits"])==width)]
            values = {m+"_ms":round(mean(data[n,arm,cap][m] for n in ids),6) for m in ("wall","cpu","factor","a4")}
            summary.append(dict(bits=width,arm=arm,workers=cap,inputs=len(ids),**values,
                                max_rss_MiB=round(max(b["peak_rss_bytes"] for b in blocks_here)/2**20,3)))
        for cap,vo in ((1,"native_q8"),(2,"coop_native")):
            def ratio(group):
                return sum(data[n,"yafu",cap]["wall"] for n in group)/sum(data[n,vo,cap]["wall"] for n in group)
            boot=sorted(ratio(g) for g in draws)
            ratios.append(dict(bits=width,workers=cap,inputs=len(ids),
                               vo_quicker=sum(data[n,vo,cap]["wall"]<data[n,"yafu",cap]["wall"] for n in ids),
                               yafu_over_vo=round(ratio(ids),6),lo95=round(boot[124],6),hi95=round(boot[4874],6)))
    table("summary.tsv",summary)
    table("ratios.tsv",ratios)
    print("Verified 216 scored and 72 warm, 576 A4 verdicts")


if __name__ == "__main__":
    main()
