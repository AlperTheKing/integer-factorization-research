"""Replay the frozen eleven-curve policy against both TIFA releases on the same holdout."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
import random
from statistics import mean, median, quantiles
import subprocess

from timing import HERE, REPS, SHARED, STOCK, WIDTHS, api, check_selection, digest, fixtures
from timing import load_a4, load_arm, measured, write_table

ARMS = (*STOCK, "flint", "join11", "tifa052", "join052", "yamauto")
REFS = (*STOCK, "flint", "tifa052", "yamauto")
SEED = 0x52D10A


def build_flint(stock, flint):
    source = SHARED / "bridge.c"
    lib = flint / "lib/libflint.dylib"
    table = stock / "fixtures.h"
    pins = json.loads((SHARED / "build.json").read_text())["sha256"]
    prior = json.loads((HERE / "build.json").read_text())["sha256"]
    if digest(lib) != pins[lib.name] or digest(source) != pins[source.name] or digest(table) != prior[table.name]:
        raise ValueError("reference FLINT library, bridge or fixed input table changed")
    output = stock / "flint.dylib"
    subprocess.run(["clang", "-dynamiclib", "-O3", "-DNDEBUG", "-DREF_FLINT", f"-I{flint/'include'}",
                    f"-I{stock}", str(source), f"-L{flint/'lib'}", f"-Wl,-rpath,{lib.resolve().parent}",
                    "-lflint", "-o", output], check=True)
    hashes = {p.name: digest(p) for p in [source, lib, table, output]}
    return {"sha256": hashes, "compiler": subprocess.check_output(["clang", "--version"], text=True).splitlines()[0]}


def release_arm(arm, stock, native, yama):
    if arm == "flint":
        lib = stock / "flint.dylib"
        hashes = json.loads((HERE / "flint.json").read_text())["sha256"]
    elif arm == "yamauto":
        receipt = json.loads((HERE.parent / "resources/yama/build.json").read_text())
        lib = yama / "yamauto.dylib"
        hashes = {lib.name: receipt["dylib_sha256"]}
        baseline = json.loads((HERE / "build.json").read_text())["sha256"]["inputs.tsv"]
        if receipt["manifest_sha256"] != baseline:
            raise ValueError("Yamaquasi input manifest differs")
    elif arm in ("join052", "tifa052"):
        lib = native / (arm + ".dylib")
        receipt = json.loads((HERE.parent / "native/release052.json").read_text())
        hashes = receipt["dylibs"]
        baseline = json.loads((HERE / "build.json").read_text())["sha256"]["inputs.tsv"]
        if receipt["sources"]["inputs.tsv"] != baseline:
            raise ValueError("new release input manifest differs")
    else:
        return load_arm(arm, stock, native)
    if digest(lib) != hashes[lib.name]:
        raise ValueError(("changed release fixture library", lib))
    return api.Api(lib)


def run(stock, native, yama, a4_path):
    check_selection()
    lock = json.loads((HERE.parent / "selection.json").read_text())
    if lock["primary"] != "join11":
        raise ValueError("unexpected locked development winner")
    panel = fixtures()
    cases = [r for r in panel if r["split"] == "holdout"]
    a4 = load_a4(a4_path)
    raw = []
    services = {}
    try:
        for arm in ARMS:
            services[arm] = release_arm(arm, stock, native, yama)
            if not measured(services[arm], arm, panel[0], a4)["ok"]:
                raise ValueError(("invalid warm-up", arm))
        for rep in range(REPS):
            order = cases.copy()
            random.Random(SEED + rep).shuffle(order)
            for case in order:
                idx = int(case["idx"])
                arms = list(ARMS)
                random.Random(SEED + (rep//2)*1009 + idx).shuffle(arms)
                if rep % 2:
                    arms.reverse()
                for position, arm in enumerate(arms):
                    result = measured(services[arm], arm, case, a4)
                    raw.append(dict(idx=idx, width=int(case["width"]), rep=rep, position=position,
                                    arm=arm, **result))
    finally:
        for service in services.values():
            service.close()
    write_table(HERE / "release-holdout.tsv.gz", raw, compress=True)
    if not all(row["ok"] for row in raw):
        raise ValueError("at least one release replay output failed")


def analyze():
    raw = defaultdict(list)
    with gzip.open(HERE / "release-holdout.tsv.gz", "rt") as stream:
        for r in csv.DictReader(stream, delimiter="\t"):
            if r["ok"] != "1":
                raise ValueError(("invalid call", r))
            raw[int(r["width"]), int(r["idx"]), r["arm"]].append(int(r["service_ns"]))
    if len(raw) != len(ARMS)*120 or any(len(t) != REPS for t in raw.values()):
        raise ValueError("release panel has missing cells")
    matrix = {}
    for w in WIDTHS:
        ids = sorted({i for width, i, arm in raw if width == w})
        if len(ids) != 20:
            raise ValueError(("unexpected width block", w))
        matrix[w] = [[median(raw[w, i, arm]) for i in ids] for arm in ARMS]
    reference = [ARMS.index(a) for a in REFS]
    comparisons = (("best-stock", "join11"), ("best-stock", "join052"),
                   ("tifa052", "join052"), ("tifa", "tifa052"), ("join11", "join052"))
    index_pairs = [(None if left == "best-stock" else ARMS.index(left), ARMS.index(right))
                   for left, right in comparisons]

    def paired(sums):
        best = min(sums[i] for i in reference)
        return [(best if i is None else sums[i]) / sums[j] for i, j in index_pairs]

    bounds = defaultdict(list)
    rng = random.Random(0xB0052052)
    for _ in range(10000):
        pool = [0]*len(ARMS)
        for w in WIDTHS:
            draw = [rng.randrange(20) for _ in range(20)]
            sums = [sum(arr[i] for i in draw) for arr in matrix[w]]
            pool = [a+b for a,b in zip(pool,sums)]
            for j, value in enumerate(paired(sums)):
                bounds[w,j].append(value)
        for j, value in enumerate(paired(pool)):
            bounds["all",j].append(value)
    stats = []
    ratios = []
    for width in (*WIDTHS,"all"):
        widths = WIDTHS if width == "all" else (width,)
        times = [[v for w in widths for v in matrix[w][a]] for a in range(len(ARMS))]
        sums = list(map(sum,times))
        for pos, arm in enumerate(ARMS):
            stats.append(dict(width=width,arm=arm,inputs=len(times[pos]),mean_service_ms=f"{mean(times[pos])/1e6:.9f}"))
        for j, (left, right) in enumerate(comparisons):
            num = min(reference,key=sums.__getitem__) if left == "best-stock" else ARMS.index(left)
            den = ARMS.index(right)
            cuts = quantiles(bounds[width,j],n=40,method="inclusive")
            ratios.append(dict(width=width,comparison=left,numerator=ARMS[num],denominator=right,
                               ratio=f"{sums[num]/sums[den]:.6f}",ci_2_5pct=f"{cuts[0]:.6f}",
                               ci_97_5pct=f"{cuts[-1]:.6f}",denominator_faster_inputs=sum(a>b for a,b in zip(times[num],times[den]))))
    write_table(HERE / "summary-release.tsv",stats)
    write_table(HERE / "release-intervals.tsv",ratios)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    work = p.add_subparsers(dest="operation",required=True)
    fl = work.add_parser("build-flint")
    fl.add_argument("--stock",type=Path,required=True)
    fl.add_argument("--flint",type=Path,required=True)
    time = work.add_parser("time")
    for name in ("stock","native","yama","a4"):
        time.add_argument("--"+name,type=Path,required=True)
    work.add_parser("summarize")
    args = p.parse_args()
    if args.operation == "build-flint":
        print(json.dumps(build_flint(args.stock,args.flint),indent=2))
    elif args.operation == "time":
        run(args.stock,args.native,args.yama,args.a4)
    else:
        analyze()
