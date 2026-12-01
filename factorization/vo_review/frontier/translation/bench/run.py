"""Collect complete-service clocks with independent result checks on the labelled panel."""
import argparse
from collections import defaultdict
import csv
import ctypes
import gzip
import importlib.util
import io
import json
from pathlib import Path
import random
from statistics import mean, median, quantiles

from build import digest, HERE, rows, SHARED

spec = importlib.util.spec_from_file_location("fixture_api", SHARED/"bench.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

VO = tuple(a+"_"+build for build in ("default","scalar") for a in ("stock","selector","selector_root"))
REFS = ("msiqs","tifa052")
ARMS = VO + REFS
SEED = 0xB38A4961
REPS = 6


def library(arm, args):
    if arm not in ARMS:
        raise ValueError(arm)
    return (args.native if arm in VO else args.refs)/(arm+".dylib")


def ensure_pinned(args):
    refs = json.loads((HERE/"build.json").read_text())
    native = json.loads((HERE.parent/"native/build.json").read_text())
    for arm in ARMS:
        lib = library(arm,args)
        pin = native if arm in VO else refs
        if digest(lib) != pin["libraries"][lib.name]:
            raise ValueError(("library changed", lib))
    if digest(args.a4) != refs["a4_sha256"]:
        raise ValueError("A4 changed")


def a4_verifier(path):
    return api.bind(ctypes.CDLL(str(path.resolve())), "a4pair_verdict",
                    [ctypes.c_uint64,ctypes.c_uint64],ctypes.c_int)


def measure(solver, arm, row, a4):
    n, p, q = (int(row[k]) for k in ("n","p","q"))
    factors, verdicts, _, ok, extract, full = api.measure(solver,arm,int(row["idx"]),n,a4)
    if not ok or factors != [p,q] or len(verdicts) != 2 or not all(x in (1,2) for x in verdicts):
        raise ValueError(("incorrect output",arm,row["idx"],factors,verdicts))
    return dict(p=p,q=q,a4_p=verdicts[0],a4_q=verdicts[1],extract_ns=extract,service_ns=full)


def save(name, data):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, data[0].keys(), delimiter="\t",lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
    contents = buffer.getvalue().encode()
    dest = HERE/name
    tmp = dest.with_suffix(dest.suffix+".tmp")
    tmp.write_bytes(gzip.compress(contents,mtime=0) if dest.suffix==".gz" else contents)
    tmp.replace(dest)


def collect(args):
    ensure_pinned(args)
    panel = rows()
    a4 = a4_verifier(args.a4)
    services = {}
    raw = []
    try:
        for arm in ARMS:
            services[arm] = api.Api(library(arm,args))
            if services[arm].extract(len(panel),False):
                raise ValueError(("unexpected unlisted fixture",arm))
            measure(services[arm],arm,panel[0],a4)
        for rep in range(REPS):
            order = panel[1:].copy()
            random.Random(SEED+rep).shuffle(order)
            for r in order:
                idx = int(r["idx"])
                seq = list(ARMS)
                random.Random(SEED + 1009*(rep//2) + idx).shuffle(seq)
                if rep%2:
                    seq.reverse()
                for pos,arm in enumerate(seq):
                    v = measure(services[arm],arm,r,a4)
                    raw.append(dict(split=r["split"],idx=idx,rep=rep,position=pos,arm=arm,**v))
    finally:
        for s in services.values():
            s.close()
    save("calls.tsv.gz",raw)


def summarize():
    with gzip.open(HERE/"calls.tsv.gz","rt") as f:
        data = list(csv.DictReader(f,delimiter="\t"))
    cases = rows()[1:]
    lookup = {int(r["idx"]):r for r in cases}
    ns = defaultdict(dict)
    for r in data:
        idx, rep, arm = int(r["idx"]), int(r["rep"]), r["arm"]
        if arm not in ARMS or rep not in range(REPS) or rep in ns[idx,arm]:
            raise ValueError(("invalid clock",idx,rep,arm))
        expected = lookup[idx]
        if any(r[k] != expected[k] for k in ("p","q","split")) or not {r["a4_p"],r["a4_q"]} <= {"1","2"}:
            raise ValueError(("invalid output",idx,arm))
        ns[idx,arm][rep] = int(r["service_ns"])
    if len(ns) != len(cases)*len(ARMS) or any(len(s) != REPS or min(s.values()) <= 0 for s in ns.values()):
        raise ValueError("incomplete panel")
    summary, intervals = [], []
    splits = list(dict.fromkeys(r["split"] for r in cases))
    for split in splits:
        ids = [int(r["idx"]) for r in cases if r["split"]==split]
        clocks = {arm:[median(ns[i,arm].values()) for i in ids] for arm in ARMS}
        for arm, values in clocks.items():
            summary.append(dict(split=split,inputs=len(ids),arm=arm,mean_input_median_ms=f"{mean(values)/1e6:.7f}"))
        comparisons = [(a,b) for b in VO if not b.startswith("stock") for a in ["stock_"+b.split("_")[-1]]]
        comparisons += [("selector_default","selector_root_default"),("msiqs","selector_root_default"),("tifa052","selector_root_default")]
        for a,b in comparisons:
            x,y = clocks[a],clocks[b]
            n = len(ids)
            rng = random.Random(SEED+991)
            ratios = []
            for _ in range(10000):
                ix = rng.choices(range(n),k=n)
                ratios.append(sum(x[j] for j in ix)/sum(y[j] for j in ix))
            cuts=quantiles(ratios,n=40,method="inclusive")
            intervals.append(dict(split=split,inputs=n,control=a,candidate=b,ratio=f"{sum(x)/sum(y):.6f}",
                                  ci_low=f"{cuts[0]:.6f}",ci_high=f"{cuts[-1]:.6f}",
                                  candidate_faster=sum(u>v for u,v in zip(x,y))))
    save("summary.tsv",summary)
    save("ratios.tsv",intervals)


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("time","analyze"))
    for name in ("a4","native","refs"):
        p.add_argument("--"+name,type=Path)
    return p.parse_args()


if __name__=="__main__":
    args = arguments()
    if args.action=="time":
        if any(getattr(args,v) is None for v in ("a4","native","refs")):
            raise SystemExit("--a4, --native and --refs required")
        collect(args)
    else:
        summarize()
