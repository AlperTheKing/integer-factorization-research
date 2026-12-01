"""Validate every endpoint and summarize the frozen transfer comparisons."""
import csv
import gzip
import json
import random
import statistics as stats
from collections import defaultdict
from pathlib import Path

from build import ARMS, HERE
def write_table(path,rows):
    with path.open("w") as f:
        writer = csv.DictWriter(f,list(rows[0]),delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def records(filename):
    path = HERE/filename
    opener = gzip.open if path.suffix==".gz" else open
    with opener(path,"rt") as f:
        return list(csv.DictReader(f,delimiter="\t"))


def main():
    providers = [*ARMS,"root_cache"]
    panel = {r["n_hex"]:r for r in records("inputs.tsv")}
    calls,blocks = records("calls.tsv.gz"),records("blocks.tsv")
    assert len(panel)==24 and len(calls)==360 and len(blocks)==90
    with gzip.open(HERE/"receipts.jsonl.gz","rt") as f:
        receipts = [json.loads(line) for line in f]
    assert len(receipts)==90
    for b,r in zip(blocks,receipts):
        assert b["status"]==r["status"]=="0" and len(r["lines"])==int(b["valid"])==4
    data,seen = defaultdict(list),set()
    for row in calls:
        n,arm = row["n_hex"],row["arm"]
        fixture = panel[n]
        block = n,arm,row["repeat"]
        assert block not in seen and arm in providers and row["workers"]=="1"
        seen.add(block)
        assert all(row[key]==fixture[key] for key in ("bits","seed","group","index","p_hex","q_hex"))
        assert int(n,16) == int(row["p_hex"],16)*int(row["q_hex"],16)
        assert row["p_status"] in ("1","2") and row["q_status"] in ("1","2")
        assert 0<int(row["factor_ns"])+int(row["a4_ns"])<=int(row["wall_ns"])
        if row["group"]=="balanced":
            data[n,arm].append(row)
    assert len(data)==90 and all(len(rows)==3 for rows in data.values())
    mids, per_input = {},[]
    for (n,arm),rs in data.items():
        ms = {key:stats.median(int(r[key+"_ns"]) for r in rs)/1e6 for key in ("wall","cpu","factor","a4")}
        mids[n,arm] = ms
        per_input.append(dict(seed=panel[n]["seed"],bits=panel[n]["bits"],index=panel[n]["index"],
                              n_hex=n,arm=arm,**{key+"_ms":round(v,6) for key,v in ms.items()}))
    write_table(HERE/"medians.tsv",sorted(per_input,key=lambda r:(r["bits"],r["seed"],r["index"],r["arm"])))
    summary,ratios = [],[]
    for width in ("pooled","198","200","206"):
        ids=sorted(n for n,r in panel.items() if r["group"]=="balanced" and (width=="pooled" or r["bits"]==width))
        strata=sorted({(panel[n]["bits"],panel[n]["seed"]) for n in ids})
        groups=[[n for n in ids if (panel[n]["bits"],panel[n]["seed"])==a] for a in strata]
        assert all(len(s)==3 for s in groups)
        for arm in providers:
            rss=max(int(b["peak_rss_bytes"]) for b in blocks if b["arm"]==arm and (width=="pooled" or b["bits"]==width))
            val={key+"_ms":round(stats.mean(mids[n,arm][key] for n in ids),5) for key in ("wall","cpu","factor","a4")}
            summary.append(dict(bits=width,arm=arm,inputs=len(ids),**val,rss_MiB=round(rss/2**20,3)))
        rng=random.Random(3643129)
        samples = [[n for g in groups for n in rng.choices(g,k=3)] for _ in range(10000)]
        for ref,arm in (("native_q9","native_q8"),("scalar_q9","scalar_q8"),("root_cache","native_q8"),
                        ("root_cache","native_q9"),("native_q8","scalar_q8"),("native_q9","scalar_q9")):
            x,y = {n:mids[n,ref]["wall"] for n in ids},{n:mids[n,arm]["wall"] for n in ids}
            ratios_boot = sorted(sum(x[n] for n in draw)/sum(y[n] for n in draw) for draw in samples)
            ratios.append(dict(bits=width,reference=ref,candidate=arm,inputs=len(ids),quicker=sum(y[n]<x[n] for n in ids),
                               ratio=round(sum(x.values())/sum(y.values()),6),lo95=round(ratios_boot[249],6),
                               hi95=round(ratios_boot[9749],6)))
    write_table(HERE/"summary.tsv",summary)
    write_table(HERE/"ratios.tsv",ratios)
    print("270 scored endpoints, 90 warms and 720 A4 decisions verified")


if __name__=="__main__":
    main()
