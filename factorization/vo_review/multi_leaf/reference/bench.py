"""Interleaved full native API timings and a separately recorded first-split control."""
import argparse
import csv
import ctypes as c
import hashlib
import json
from math import prod
from pathlib import Path
import random
from statistics import mean, median
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
FIXTURES = HERE.parent / "inputs.tsv"
ARMS = ("vo_scalar","msiqs","vo_default","flint","tifa","first_vo")
WORDS = c.c_uint64 * 4
OUTPUT = WORDS * 4


def bind(lib, name, args, ret):
    fn = getattr(lib,name)
    fn.argtypes,fn.restype = args,ret
    return fn


class Api:
    def __init__(self, path):
        self.lib = c.CDLL(str(path.resolve()))
        self.call = bind(self.lib,"fixture_call",[c.c_uint,c.c_int,c.POINTER(WORDS)],c.c_int)
        self.close = bind(self.lib,"fixture_close",[],None)
        if not bind(self.lib,"fixture_init",[],c.c_int)():
            raise RuntimeError(path)

    def extract(self, idx, partial):
        output = OUTPUT()
        count = self.call(idx,partial,output)
        if not 0 <= count <= 4:
            raise ValueError(("bad length",idx,count))
        return [sum(limb << (64*j) for j,limb in enumerate(words)) for words in output[:count]]


def measure(api, arm, idx, n, a4):
    start = perf_counter_ns()
    first = arm == "first_vo"
    values = api.extract(idx,first)
    mid = perf_counter_ns()
    divisor = None
    if first and values:
        divisor = values[0]
        if 1 < divisor < n and n % divisor == 0:
            values.append(n//divisor)
    values.sort()
    product_ok = bool(values) and values[0] > 1 and prod(values) == n
    verdicts = [] if first else [a4(x>>64, x & (2**64-1)) if x.bit_length()<=128 else 0 for x in values]
    end = perf_counter_ns()
    return values, verdicts, divisor, product_ok, mid-start, end-start


def summarize(calls):
    groups = {}
    for r in calls:
        groups.setdefault((r["k"],r["arm"],r["idx"]),[]).append(r)
    with (HERE / "summary.tsv").open("w",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(("k","arm","inputs","failed_calls","mean_median_extract_ms","mean_median_full_ms",
                    "panel_a_full_ms","panel_b_full_ms"))
        for k in (3,4):
            for arm in ARMS:
                cells = [g for (width,a,_),g in groups.items() if width==k and a==arm]
                if len(cells)!=12 or any(len(g)!=4 for g in cells):
                    raise ValueError("incomplete raw table")
                failed = sum(1-r["ok"] for g in cells for r in g)
                stats = []
                if not failed:
                    for clock, tag in (("extract_ns",None),("full_ns",None),("full_ns","a"),("full_ns","b")):
                        stats.append(f"{mean(median(r[clock] for r in g) for g in cells if tag is None or g[0]['panel']==tag)/1e6:.6f}")
                w.writerow((k,arm,len(cells),failed,*(stats or [""]*4)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",type=Path,required=True)
    p.add_argument("--a4",type=Path,required=True)
    args = p.parse_args()
    hashes = json.loads((HERE/"build.json").read_text())["sha256"]
    if hashlib.sha256(FIXTURES.read_bytes()).hexdigest() != hashes["inputs.tsv"]:
        raise ValueError("fixed manifest differs")
    with FIXTURES.open() as f:
        rows = [(int(r["idx"]),r["panel"],int(r["k"]),int(r["n"]),
                 sorted(int(r[x]) for x in ("p0","p1","p2","p3") if r[x])) for r in csv.DictReader(f,delimiter="\t")]
    if len(rows) != 24 or any(k!=len(labels) or prod(labels)!=n for _,_,k,n,labels in rows):
        raise ValueError("invalid fixed labels")
    a4_sha = "53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae"
    if hashlib.sha256(args.a4.read_bytes()).hexdigest()!=a4_sha:
        raise ValueError("A4 differs")
    a4 = bind(c.CDLL(str(args.a4.resolve())),"a4pair_verdict",[c.c_uint64,c.c_uint64],c.c_int)
    apis = {}
    for arm in ARMS[:-1]:
        path = args.build / (arm+".dylib")
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[path.name]:
            raise ValueError(("library differs",arm))
        apis[arm] = Api(path)
    controls = {**apis,"first_vo":apis["vo_default"]}
    calls = []
    try:
        for k in (3,4):
            idx,_,_,n,_ = next(row for row in rows if row[2]==k)
            for arm in ARMS:
                measure(controls[arm],arm,idx,n,a4)
        for rep in range(4):
            order = rows.copy()
            random.Random(810421+rep).shuffle(order)
            for idx,panel,k,n,labels in order:
                for position in range(len(ARMS)):
                    arm = ARMS[(idx+rep+position)%len(ARMS)]
                    values,vs,divisor,ok,extract,full = measure(controls[arm],arm,idx,n,a4)
                    if arm == "first_vo":
                        ok = ok and len(values)==2
                    else:
                        ok = ok and values==labels and all(v in (1,2) for v in vs)
                    calls.append(dict(idx=idx,panel=panel,k=k,rep=rep,position=position,arm=arm,
                                      values=",".join(map(str,values)),a4=",".join(map(str,vs)),divisor=divisor or "",
                                      ok=int(ok),extract_ns=extract,full_ns=full))
        with (HERE / "calls.tsv").open("w",newline="") as f:
            w = csv.DictWriter(f,fieldnames=calls[0].keys(),delimiter="\t",lineterminator="\n")
            w.writeheader()
            w.writerows(calls)
        # The public msiqs API can return a multiplicative partition. Check whether
        # invoking the CLI's recursive complete-factor collector changed that result.
        with (HERE / "partition.tsv").open("w",newline="") as f:
            w = csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow(("idx","k","one_gmp_siqs_partition","reconstructs","already_complete"))
            for idx,_,k,n,labels in rows:
                values = sorted(apis["msiqs"].extract(idx, True))
                if not values or prod(values)!=n:
                    raise ValueError(("invalid msiqs partition",idx,values))
                w.writerow((idx,k,",".join(map(str,values)),1,int(values==labels)))
        summarize(calls)
    finally:
        for api in apis.values():
            api.close()


if __name__ == "__main__":
    main()
