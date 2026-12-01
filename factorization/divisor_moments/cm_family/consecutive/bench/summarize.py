"""Audit both complete-output panels and each of the four uncensored curve attempts."""
import csv
import gzip
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

here = Path(__file__).resolve().parent
arms = ["full24","sparse24","full48","sparse48","wheel","edwards"]
seen_inputs = set()
for panel, path in [("primary","../../../octahedral/wide/labels.tsv"),("confirmation","labels.tsv")]:
    labels = {}
    with (here/path).open() as f:
        for r in csv.DictReader(f,delimiter="\t"):
            n,p,q = (int(r[col]) for col in ("n","p","q"))
            assert n == p*q and p < q and n.bit_length() == int(r["bits"])
            for v in (p,q):
                assert all(v % i for i in range(2,math.isqrt(v)+1))
            labels[n] = (p,q)
    assert len(labels)==144 and not (labels.keys() & seen_inputs)
    seen_inputs.update(labels)
    raw = defaultdict(list)
    with gzip.open(here/f"{panel}.tsv.gz","rt") as f:
        for row in csv.DictReader(f,delimiter="\t"):
            n=int(row["n"])
            assert labels[n] == (int(row["p"]),int(row["q"]))
            assert int(row["extract_ns"]) <= int(row["complete_ns"])
            raw[n,row["arm"]].append(row)
    with gzip.open(here/f"{panel}_audit.tsv.gz","rt") as f:
        audit = list(csv.DictReader(f,delimiter="\t"))
    assert len(audit)==576
    for arm in arms[:4]:
        for n in labels:
            hits=[r for r in audit if int(r["n"])==n and r[arm]!="-"]
            stage=raw[n,arm][0]
            assert bool(hits)==(stage["source"]=="family")
            if hits:
                first=min(hits,key=lambda r:int(r["curve"]))
                assert int(first["curve"])==int(stage["attempts"])
                where,d=first[arm].split("/")
                assert where==stage["stage"] and int(d) in labels[n]
    for n in labels:
        for arm in arms:
            rows=raw[n,arm]
            assert sorted(int(r["pass"]) for r in rows)==[0,1,2,3]
            assert len({(r["source"],r["stage"],r["attempts"]) for r in rows})==1
        for k in range(4):
            assert sorted(int(raw[n,arm][k]["slot"]) for arm in arms)==list(range(6))
    print(panel)
    print("bits\tarm\thits\tmean_extract_us\tmean_complete_us\tstages\tpass_extract_vs_edwards")
    for bits in ["all",48,56,60]:
        ns=[n for n in labels if bits=="all" or n.bit_length()==bits]
        for arm in arms:
            def m(col):
                return mean(median(int(r[col]) for r in raw[n,arm]) for n in ns)/1000
            sources=Counter(raw[n,arm][0]["stage"] for n in ns if raw[n,arm][0]["source"]=="family")
            ratios=[sum(int(raw[n,arm][k]["extract_ns"]) for n in ns)/
                    sum(int(raw[n,"edwards"][k]["extract_ns"]) for n in ns) for k in range(4)]
            print(bits,arm,sum(sources.values()),f'{m("extract_ns"):.3f}',f'{m("complete_ns"):.3f}',
                  ",".join(f"{c}={v}" for c,v in sorted(sources.items())) or "-",
                  ",".join(f"{v:.3f}" for v in ratios),sep="\t")
    print("K\tcurve_full_only\tcurve_both\tcurve_sparse_only\tcurve_neither\tinput_full_only\tinput_both\tinput_sparse_only\tinput_neither")
    for k in [24,48]:
        full,sparse=f"full{k}",f"sparse{k}"
        curves=Counter((r[full]!="-",r[sparse]!="-") for r in audit)
        inputs=Counter(tuple(raw[n,arm][0]["source"]=="family" for arm in (full,sparse)) for n in labels)
        keys=[(True,False),(True,True),(False,True),(False,False)]
        print(k,*(s[key] for s in (curves,inputs) for key in keys),sep="\t")
    if panel == "primary":
        print()
