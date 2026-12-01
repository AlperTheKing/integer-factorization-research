"""Validate the archived process results and summarize per-input median timings."""
import csv
import gzip
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

here = Path(__file__).resolve().parent
def rows(name):
    path=here/name
    with (gzip.open(path,"rt") if name.endswith(".gz") else path.open()) as f:
        return list(csv.DictReader(f,delimiter="\t"))
def prime(n):
    from math import isqrt
    return n>1 and all(n%k for k in range(2,isqrt(n)+1))
inputs={int(r["n"]):int(r["bits"]) for r in rows("inputs.tsv")}
labels={int(r["n"]):(int(r["p"]),int(r["q"])) for r in rows("labels.tsv")}
assert len(inputs)==30 and set(inputs)==set(labels)
old_paths=[here/"../../../octahedral/wide/inputs.tsv",here/"../bench/inputs.tsv"]
for path in old_paths:
    with path.open() as f:
        assert set(inputs).isdisjoint(int(r["n"]) for r in csv.DictReader(f,delimiter="\t"))
for n,(p,q) in labels.items():
    assert p*q==n and p<q and prime(p) and prime(q) and n.bit_length()==inputs[n]
methods=["direct48","deriv48","direct256","deriv256","direct1024","deriv1024","edwards"]
prefix="blocked_" if sys.argv[1:] == ["blocked"] else ""
if prefix:
    print("Direct names denote the strengthened blocked/direct control: 256 pairs, four streams, early exit")
raw=rows(prefix+"timings.tsv.gz")
phase=rows(prefix+"phase.tsv.gz")
mem=rows(prefix+"memory.tsv")
assert len(raw)==7*3*30 and len(phase)==6*3*30
def index(data,nmethods):
    by=defaultdict(list)
    for row in data:
        n=int(row["n"])
        assert int(row["bits"])==inputs[n]
        by[n,row["arm"]].append(row)
    assert len(by)==30*nmethods
    for group in by.values():
        assert sorted(int(r["pass"]) for r in group)==[0,1,2]
    return by
measured=index(raw,7)
phases=index(phase,6)
for r in raw:
    assert labels[int(r["n"])]==(int(r["p"]),int(r["q"]))
    assert int(r["complete_ns"])>=int(r["extract_ns"])>0
for n in inputs:
    for k in (48,256,1024):
        d=measured[n,f"direct{k}"]; p=measured[n,f"deriv{k}"]
        assert len({(r["attempts"],r["stage"]) for r in d+p})==1
        d=phases[n,f"direct{k}"];p=phases[n,f"deriv{k}"]
        assert len({(bool(int(r["d"])),r["stage"],r["labels"]) for r in d+p})==1
        for r in d+p:
            if int(r["d"]): assert int(r["d"]) in labels[n]
def per(rows,col,ns,arm):
    return mean(median(int(r[col]) for r in rows[n,arm]) for n in ns)/1000
def print_width(bits):
    ns=[n for n in inputs if bits==0 or inputs[n]==bits]
    print(f"\nWidth {bits or 'all'}, n={len(ns)}, mean of per-input medians in microseconds")
    print("arm       hits  extraction   with A4  timed-phase n   table*   affine*   compare*   rss KiB")
    for a in methods:
        source=[measured[n,a][0]["stage"] for n in ns]
        hits=sum(s not in ("flint","edwards") for s in source)
        rss=median(int(r["peak_rss_bytes"]) for r in mem if r["arm"]==a)/1024
        extract=per(measured,"extract_ns",ns,a); total=per(measured,"complete_ns",ns,a)
        text=f"{a:10s} {hits:3d} {extract:11.2f} {total:9.2f}"
        if a!="edwards":
            usable=[n for n in ns if phases[n,a][0]["stage"]=="comparison"]
            text+=f" {len(usable):13d}"
            text+="".join(f" {per(phases,col,usable,a):9.2f}" for col in ("table_ns","affine_ns","comparison_ns"))
        else: text+=" "*43
        print(text+f" {rss:8.1f}")
    for k in (48,256,1024):
        d=f"direct{k}";p=f"deriv{k}"
        usable=[n for n in ns if phases[n,p][0]["stage"]=="comparison"]
        ratios=[per(phases,"comparison_ns",usable,d)/per(phases,"comparison_ns",usable,p)]
        ratios += [per(measured,col,ns,d)/per(measured,col,ns,p) for col in ("extract_ns","complete_ns")]
        print(f"K={k} direct/FLINT derivative, compare/extract/inclusive:", "/".join(f"{x:.3f}" for x in ratios))
for bits in [0,48,56,60]: print_width(bits)
print("\n* first blind curve, restricted to inputs reaching the coordinate comparison; RSS from separate complete-process runs.")
print("All 630 complete outputs, 540 phase rows, independent labels and paired detection stages verified.")

# Interval uncertainty from sampling inputs within each of the three balanced
# size classes. This does not model changes in machine load or in libraries.
import random
rng=random.Random(0x69e14020b19859ac)
print("\nPaired and width-stratified percentile bootstrap for K=1024 extraction, 10,000 replicates")
cache={n: [median(int(r["extract_ns"]) for r in measured[n,arm]) for arm in ["direct1024","deriv1024"]] for n in inputs}
groups=[[n for n in inputs if inputs[n]==bits] for bits in [48,56,60]]
results=[]
for repeat in range(10000):
    sample=[rng.choice(g) for g in groups for _ in g]
    results.append(sum(cache[n][0] for n in sample)/sum(cache[n][1] for n in sample))
results.sort()
print(f"95% interval for ratio of mean per-input medians: [{results[249]:.3f}, {results[9749]:.3f}]")
for k in [48,256,1024]:
    from collections import Counter
    print(f"K={k} completed per-input source counts:",dict(Counter(measured[n,f"deriv{k}"][0]["stage"] for n in inputs)))
base={n:median(int(r["extract_ns"]) for r in measured[n,"edwards"])/1000 for n in inputs}
for k in [48,256,1024]:
    missed=[n for n in inputs if measured[n,f"deriv{k}"][0]["stage"] in ("edwards","flint")]
    fallback=sum(base[n] for n in missed)/len(inputs)
    mean_base=mean(base.values())
    allowance=mean_base-fallback
    print(f"K={k} zero-cost prefix, matched Edwards control: remaining fallback {fallback:.2f} us/input, break-even prefix {allowance:.2f} us/input, extraction speed ceiling {mean_base/fallback:.2f}x")
