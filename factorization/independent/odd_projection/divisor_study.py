"""Complete, scalar benchmark of the bounded sieve-row/order probe on fresh primes."""
import argparse
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
from time import perf_counter_ns
from concurrent.futures import ThreadPoolExecutor

from solver_study import read, sha, write

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARMS = ("tifa", "unpowered", "root_only", "row_divisors", "smooth_order")
COUNTERS = ["rows", "divisors", "powers", "saturated", "peak_divisors"]
SEEDS = [713287, 713311]


def build(directory, library):
    rust = ["rustc", "--edition=2021", "-C", "opt-level=3", "-C", "target-cpu=generic",
            "-C", "no-vectorize-loops", "-C", "no-vectorize-slp"]
    subprocess.run(rust + ["-C", "overflow-checks=on", "--test", HERE/"divisor_rows.rs",
                           "-o", directory/"check"], check=True)
    subprocess.run([directory/"check", "divisor_tests"], check=True)
    archive = directory/"libdivisors.a"
    subprocess.run(rust + ["-C", "panic=abort", "--crate-type=staticlib", HERE/"divisor_rows.rs",
                           "-o", archive], check=True)
    commands = json.loads((library/"build.json").read_text())["commands"]
    link = next(cmd.copy() for cmd in commands if cmd[-1].endswith("/runner"))
    pos = next(i for i, arg in enumerate(link) if arg.endswith("hybrid_range_service.c"))
    link[pos:pos+2] = [str(HERE/"solver.c"), str(archive)]
    link[-1] = str(directory/"runner")
    subprocess.run(link, check=True)


def schedule(cases):
    # Across ten rounds every arm occupies every slot twice, both directions.
    result = []
    for rep in range(10):
        order = list(range(5))
        if rep >= 5:
            order.reverse()
        for idx in random.Random(917221 + rep).sample(range(len(cases)), len(cases)):
            start = (idx + rep) % 5
            for slot, arm in enumerate(order[start:] + order[:start]):
                result.append((rep, slot, arm, cases[idx]))
    return result


def call(directory, library, grid, seq):
    data = "".join(f"{arm} {r['n_hex']}\n" for _, _, arm, r in seq)
    cmd = [directory/"runner", library/"combined.dylib"]
    env = dict(os.environ, OMP_NUM_THREADS="1", TIFA_TUNING_DIR=str(grid.parent))
    run = subprocess.run(cmd, input=data, capture_output=True, text=True, check=True, env=env)
    if run.stderr:
        raise ValueError(run.stderr)
    rows = []
    for (rep, slot, arm, r), line in zip(seq, run.stdout.splitlines(), strict=True):
        mode, n, p, q, ns, hit, *stats = line.split()
        assert (n, p, q) == tuple(r[k] for k in ("n_hex", "p_hex", "q_hex"))
        assert mode == str(arm) and len(stats) == len(COUNTERS)
        if rep >= 0:
            rows.append(dict(rep=rep, slot=slot, arm=ARMS[arm], n_hex=n,
                             wall_ns=int(ns), hit=int(hit), **dict(zip(COUNTERS,map(int,stats)))))
    return rows


def summarize(samples, cases):
    by = {}
    for row in samples:
        by.setdefault((row["arm"], row["n_hex"]), []).append(row)
    medians = {k: statistics.median(i["wall_ns"] for i in v) for k,v in by.items()}
    moduli = [r["n_hex"] for r in cases]
    assert all(len(by[a,n]) == 10 for a in ARMS for n in moduli)
    groups = [[r["n_hex"] for r in cases if int(r["bits"]) == w] for w in range(72,105)]
    assert all(len(g) == 4 for g in groups)
    result = []
    for a in ARMS:
        def ratio(ns):
            return sum(medians["tifa", n] for n in ns) / sum(medians[a,n] for n in ns)
        rng = random.Random(917273)
        ci = sorted(ratio([n for g in groups for n in rng.choices(g,k=len(g))]) for _ in range(3000))
        records = [by[a,n][0] for n in moduli]
        for n in moduli:
            assert all(len({r[k] for r in by[a,n]}) == 1 for k in ["hit", *COUNTERS])
        result.append(dict(arm=a, inputs=len(cases), mean_us=round(statistics.mean(medians[a,n] for n in moduli)/1000,3),
                           direct_div=round(ratio(moduli),5), lo95=round(ci[74],5), hi95=round(ci[2924],5),
                           **{k: sum(r[k] for r in records) for k in ["hit", *COUNTERS[:-1]]},
                           max_divisors=max(r["peak_divisors"] for r in records)))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["freeze","single","parallel"])
    for name in ["library","grid","output"]:
        ap.add_argument(name, type=lambda s: Path(s).resolve())
    args = ap.parse_args()
    out, lib, grid = args.output, args.library, args.grid
    inputs = out/"divisor-inputs.tsv"
    if args.action == "freeze":
        out.mkdir()
        build(out, lib)
        with inputs.open("w") as target:
            subprocess.run([sys.executable, ROOT/"adic104/bench_inputs.py", "--gp", os.environ.get("GP","gp"),
                            "--seeds", *map(str,SEEDS)], check=True, stdout=target)
    pin = dict(seeds=SEEDS, arms=ARMS, rows=16, bound=127, rounds=10, group="four products of two independent primes per bit width",
               scalar="means of per-input medians with paired bootstrap within width",
               throughput="1 and 4 single-thread processes, identical 132 cases, 4 passes, separate startup per process charged",
               hashes={p.name:sha(p) for p in [Path(__file__), HERE/"divisor_rows.rs", HERE/"solver.c",
                                                HERE/"solver_study.py", ROOT/"rust104/src/curve.rs",
                                                grid, lib/"combined.dylib", out/"runner", inputs]})
    freeze = out/"divisor-freeze.json"
    if args.action == "freeze":
        freeze.write_text(json.dumps(pin,indent=2)+"\n")
        return
    assert json.loads(freeze.read_text()) == json.loads(json.dumps(pin))
    cases = read(inputs)
    warm = [(-1, 0, a, cases[j]) for j in (0,16,32) for a in range(5)]
    if args.action == "single":
        rows = call(out, lib, grid, warm + schedule(cases))
        write(out/"divisor-calls.tsv.gz", rows)
        write(out/"divisor-summary.tsv", summarize(rows, cases))
        return
    # A complete subprocess call is timed here, including startup, IPC and
    # Python-side validation. Single-call medians above use the native timer.
    plans = [(n,a) for n in (1,4) for a in (0,3)]
    records = []
    for rep in range(4):
        order = plans[rep:] + plans[:rep]
        for workers,arm in order:
            shuffled = random.Random(927283+rep).sample(cases,len(cases))
            jobs = [[(0,0,arm,r) for r in shuffled[j::workers]] for j in range(workers)]
            start = perf_counter_ns()
            with ThreadPoolExecutor(max_workers=workers) as pool:
                batches = list(pool.map(lambda task:call(out,lib,grid,task),jobs))
            elapsed = perf_counter_ns()-start
            assert sum(map(len,batches)) == len(cases)
            records.append(dict(rep=rep,processes=workers,arm=ARMS[arm],inputs=len(cases),elapsed_ns=elapsed))
    write(out/"divisor-throughput.tsv", records)


if __name__ == "__main__":
    main()
