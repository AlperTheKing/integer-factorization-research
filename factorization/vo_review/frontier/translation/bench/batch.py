"""Paired throughput on the same thirty new products with one or two resident workers."""
import argparse
import csv
from itertools import product
import json
from pathlib import Path
import random
from statistics import median, quantiles
import subprocess
import sys
from time import perf_counter_ns

import run

ARMS = ("stock_default", "selector_root_default")
SEED = 0x873F217
REPS = 6


def plan(rep):
    cases = [r for r in run.rows() if r["split"] == "fresh"]
    assert len(cases) == 30
    random.Random(SEED + rep).shuffle(cases)
    return cases


def child(args):
    solver = run.api.Api(run.library(args.arm, args))
    try:
        a4 = run.a4_verifier(args.a4)
        run.measure(solver, args.arm, run.rows()[0], a4)
        assigned = plan(args.rep)[args.lane::args.workers]
        print("ready", flush=True)
        if sys.stdin.readline() != "go\n":
            raise ValueError("worker lost its start barrier")
        for r in assigned:
            run.measure(solver, args.arm, r, a4)
        print(json.dumps([int(r["idx"]) for r in assigned]), flush=True)
    finally:
        solver.close()


def sample(args, arm, workers, rep):
    children = []
    try:
        for lane in range(workers):
            cmd = [sys.executable, "-B", str(Path(__file__).resolve()), "worker", "--arm", arm,
                   "--workers", str(workers), "--rep", str(rep), "--lane", str(lane),
                   "--native", str(args.native), "--a4", str(args.a4)]
            children.append(subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True))
        if any(p.stdout.readline() != "ready\n" for p in children):
            raise ValueError("worker failed initialization")
        start = perf_counter_ns()
        for p in children:
            p.stdin.write("go\n")
            p.stdin.flush()
        done = [json.loads(p.stdout.readline()) for p in children]
        elapsed = perf_counter_ns() - start
        tasks = [int(r["idx"]) for r in plan(rep)]
        if done != [tasks[lane::workers] for lane in range(workers)] or any(p.wait() for p in children):
            raise ValueError("batch incomplete")
        return dict(rep=rep, arm=arm, workers=workers, inputs=len(tasks), batch_ns=elapsed)
    finally:
        for p in children:
            if p.poll() is None:
                p.terminate()
                p.wait()
            p.stdin.close()
            p.stdout.close()


def collect(args):
    run.ensure_pinned(args)
    clocks = []
    for rep in range(REPS):
        order = list(product(ARMS, (1, 2)))
        random.Random(SEED + rep//2).shuffle(order)
        if rep % 2: order.reverse()
        for arm, workers in order:
            clocks.append(sample(args, arm, workers, rep))
    run.save("batch.tsv", clocks)


def analyze():
    with (run.HERE/"batch.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    times = {(r["arm"], int(r["workers"]), int(r["rep"])): int(r["batch_ns"]) for r in rows}
    if len(times) != len(rows) or len(rows) != 4*REPS or any(r["inputs"] != "30" for r in rows):
        raise ValueError("missing or repeated batch")
    pairs = [((a,1),(a,2)) for a in ARMS] + [((ARMS[0],w),(ARMS[1],w)) for w in (1,2)]
    result = []
    for a,b in pairs:
        x = [times[a+(r,)] for r in range(REPS)]
        y = [times[b+(r,)] for r in range(REPS)]
        ratios = [median(x[i] for i in ix)/median(y[i] for i in ix)
                  for ix in product(range(REPS), repeat=REPS)]
        cuts = quantiles(ratios, n=40, method="inclusive")
        result.append(dict(control=a[0], control_workers=a[1], candidate=b[0], candidate_workers=b[1],
                           median_control_ms=f"{median(x)/1e6:.6f}", median_candidate_ms=f"{median(y)/1e6:.6f}",
                           ratio=f"{median(x)/median(y):.6f}", repetition_lo=f"{cuts[0]:.6f}",
                           repetition_hi=f"{cuts[-1]:.6f}"))
    run.save("batch-summary.tsv", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("time","worker","analyze"))
    for name in ("a4","refs","native"): p.add_argument("--"+name, type=Path)
    for name in ("rep","workers","lane"): p.add_argument("--"+name, type=int)
    p.add_argument("--arm", choices=ARMS)
    args = p.parse_args()
    if args.action == "time": collect(args)
    elif args.action == "worker": child(args)
    else: analyze()
