"""Measure one fixed complete service per fresh process on the published 130-bit panel."""
import argparse
import csv
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
JOIN = HERE.parent
sys.path.insert(0, str(JOIN / "bench"))
import build
import timing


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def emit(obj):
    print(json.dumps(obj), flush=True)


def checked(service, arm, row, a4):
    values = timing.measured(service, arm, row, a4)
    if not values["ok"]:
        raise ValueError(("incomplete or incorrect result", arm, row["idx"]))


def batch_rows(rows):
    selected = [r for r in rows if int(r["replicate"]) < 4]
    # A node owns an equal number of each width. Interleave the six widths.
    selected.sort(key=lambda r: (int(r["replicate"]), int(r["width"])))
    if len(selected) != 24 or len({r["idx"] for r in selected}) != 24:
        raise ValueError("batch panel changed")
    return selected


def child(args):
    rows = build.fixtures()
    warm = rows[0]
    measured = [r for r in rows if r["split"] == "holdout"]
    assert warm["split"] == "warm" and warm["idx"] == "0" and len(measured) == 120
    a4 = timing.load_a4(args.a4)
    for col in ("p", "q"):
        x = int(warm[col])
        if a4(x >> 64, x % 2**64) not in (1, 2):
            raise ValueError("A4 warmup failed")
    # The parent checks every binary hash. Do not read the binary into the
    # child's Python heap, which would contaminate its memory high-water mark.
    baseline = rss()
    libdir = args.stock if args.arm in build.STOCK else args.native
    init_start = perf_counter_ns()
    service = timing.api.Api(libdir / (args.arm + ".dylib"))
    init_ns = perf_counter_ns() - init_start
    try:
        initialized = rss()
        first_start = perf_counter_ns()
        checked(service, args.arm, warm, a4)
        first_ns = perf_counter_ns() - first_start
        warmed = rss()
        if args.mode == "memory":
            for row in measured:
                checked(service, args.arm, row, a4)
            peak = rss()
        else:
            work = [r for r in batch_rows(measured) if int(r["replicate"]) % args.count == args.lane]
            emit({"ready": True})
            if sys.stdin.readline() != "go\n":
                raise ValueError("barrier release failed")
            for row in work:
                checked(service, args.arm, row, a4)
            emit({"done": [int(r["idx"]) for r in work]})
    finally:
        service.close()
    if args.mode == "memory":
        emit(dict(inputs=len(measured), baseline_bytes=baseline, init_bytes=initialized,
                  warm_bytes=warmed, panel_bytes=peak, closed_bytes=rss(), init_ns=init_ns,
                  first_call_ns=first_ns))


def worker_command(args, arm, mode, count=1, lane=0):
    return [sys.executable, "-B", str(HERE / "collect.py"), "--mode", mode,
            "--arm", arm, "--count", str(count), "--lane", str(lane),
            "--stock", str(args.stock), "--native", str(args.native), "--a4", str(args.a4)]


def memory_run(args, arm):
    cmd = worker_command(args, arm, "memory")
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True) as task:
        output = task.stdout.read()
        _, status, usage = os.wait4(task.pid, 0)
        task.returncode = os.waitstatus_to_exitcode(status)
        if task.returncode:
            raise subprocess.CalledProcessError(task.returncode, cmd)
    row = json.loads(output)
    row["whole_process_bytes"] = usage.ru_maxrss
    clocks = [row[k] for k in ("baseline_bytes", "init_bytes", "warm_bytes", "panel_bytes",
                                "closed_bytes", "whole_process_bytes")]
    if clocks != sorted(clocks):
        raise ValueError(("nonmonotone RSS", clocks))
    row["panel_growth_bytes"] = row["panel_bytes"] - row["baseline_bytes"]
    return row


def batch_run(args, arm, count, expected):
    children = []
    try:
        for lane in range(count):
            cmd = worker_command(args, arm, "batch", count, lane)
            children.append(subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                             text=True))
        for p in children:
            if json.loads(p.stdout.readline()) != {"ready": True}:
                raise ValueError("worker failed to reach barrier")
        start = perf_counter_ns()
        for p in children:
            p.stdin.write("go\n")
            p.stdin.flush()
        done = [json.loads(p.stdout.readline())["done"] for p in children]
        latency = perf_counter_ns() - start
        if sorted(i for lane in done for i in lane) != expected:
            raise ValueError("missing or repeated completed input")
        for p in children:
            if p.wait():
                raise ValueError(("worker failed", p.args))
        return dict(workers=count, validated_inputs=len(expected), batch_ns=latency)
    finally:
        for p in children:
            if p.poll() is None:
                p.terminate()
                p.wait()
            p.stdin.close()
            p.stdout.close()


def write_table(path, data):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def collect(args):
    if sys.platform != "darwin":
        raise RuntimeError("Darwin RSS bytes required")
    timing.check_selection()
    frozen = json.loads((JOIN / "selection.json").read_text())["primary"]
    if args.primary != frozen:
        raise ValueError(("run the training-selected primary", frozen))
    arms = (args.primary, "tifa", "vo_default", "msiqs")
    rows = build.fixtures()
    # load_arm verifies its build receipt. Isolate those allocations in this
    # coordinator before launching resident child services.
    for arm in arms:
        api = timing.load_arm(arm, args.stock, args.native)
        api.close()
    timing.load_a4(args.a4)
    if args.experiment == "memory":
        output = []
        for rep, order in enumerate((arms, arms[::-1]), 1):
            for arm in order:
                output.append(dict(rep=rep, arm=arm, **memory_run(args, arm)))
        write_table(HERE / "peak.tsv", output)
    else:
        expected = sorted(int(r["idx"]) for r in batch_rows([r for r in rows if r["split"] == "holdout"]))
        output = []
        for rep in range(4):
            for arm in (arms if rep % 2 == 0 else arms[::-1]):
                for count in ((1, 2) if rep % 2 == 0 else (2, 1)):
                    output.append(dict(rep=rep+1, arm=arm, **batch_run(args, arm, count, expected)))
        write_table(HERE / "batch.tsv", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", choices=("memory", "batch"), default="memory")
    parser.add_argument("--primary")
    for option in ("stock", "native", "a4"):
        parser.add_argument("--"+option, type=Path, required=True)
    parser.add_argument("--mode", choices=("memory", "batch"))
    parser.add_argument("--arm")
    parser.add_argument("--lane", type=int, default=0)
    parser.add_argument("--count", type=int, default=1)
    args = parser.parse_args()
    if args.mode:
        child(args)
    else:
        collect(args)
