"""Validate native tuning tables on stock, freeze, then compare both implementations."""
import argparse
import collections
import csv
import ctypes
import gzip
import io
import itertools
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile
import time

import bench

SEEDS = (111211, 111223)
POLICIES = ("default", "balanced")


def measure(panel, arms, policy):
    keys = tuple(arms)
    if len(keys) == 3:
        orders = list(itertools.permutations(keys))
    else:
        rotations = [keys[i:] + keys[:i] for i in range(len(keys))]
        orders = rotations + [o[::-1] for o in rotations]
    cases, runs = [], []
    with tempfile.TemporaryDirectory() as empty:
        for rep, order in enumerate(orders):
            rows = panel[::-1] if rep % 2 else panel[:]
            shift = (47 * rep) % len(rows)
            rows = rows[shift:] + rows[:shift]
            data = io.StringIO()
            writer = csv.DictWriter(data, fieldnames=bench.FIELDS, delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            payload = data.getvalue().encode("ascii")
            for slot, name in enumerate(order):
                exe, table = arms[name]
                tuning_dir = table.parent.resolve() if table else empty
                env = dict(os.environ, TIFA_TUNING_DIR=str(tuning_dir), OMP_NUM_THREADS="1")
                start = time.monotonic_ns()
                p = subprocess.run([exe], input=payload, capture_output=True, check=True,
                                   env=env, cwd=empty, timeout=90)
                elapsed = time.monotonic_ns() - start
                results = list(csv.DictReader(io.StringIO(p.stdout.decode()), delimiter="\t"))
                fallbacks = 0
                for r, target in zip(results, rows, strict=True):
                    if any(r[k] != target[k] for k in bench.FIELDS):
                        raise ValueError((name, r, target))
                    wall, cpu, fb = (int(r[k]) for k in ("wall_ns", "cpu_ns", "fallback"))
                    if min(wall, cpu) <= 0 or fb not in (0, 1):
                        raise ValueError("invalid service output")
                    fallbacks += fb
                    cases.append((policy, rep, slot, name, r["seed"], r["id"], int(r["bits"]), fb, wall, cpu))
                runs.append((policy, rep, slot, name, len(results), fallbacks, elapsed))
    return cases, runs


def medians(rows):
    by_input = collections.defaultdict(list)
    for _, _, _, engine, seed, i, bits, _, ns, _ in rows:
        by_input[engine, (seed, i, bits)].append(ns)
    by_method = collections.defaultdict(dict)
    for (engine, k), samples in by_input.items():
        by_method[engine][k] = statistics.median(samples) / 1000
    return by_method


def generate_holdout(args, training, file):
    bench.SEEDS = SEEDS
    rows = bench.generated_cases()
    nums = {n for _, _, _, n, _, _ in rows}
    if nums & training:
        raise ValueError("training/holdout overlap")
    for path in bench.STUDY.glob("**/*inputs*.tsv"):
        if path.resolve() == file.resolve():
            continue
        with path.open() as src:
            r = csv.DictReader((x for x in src if not x.startswith("#")), delimiter="\t")
            if r.fieldnames and "n_hex" in r.fieldnames and any(int(v["n_hex"],16) in nums for v in r):
                raise ValueError(f"overlap with {path}")
    lib = ctypes.CDLL(str(args.pari.resolve()))
    lib.pari_init.argtypes = [ctypes.c_size_t, ctypes.c_ulong]
    lib.strtoi.argtypes = [ctypes.c_char_p]
    lib.strtoi.restype = ctypes.c_void_p
    lib.isprime.argtypes = [ctypes.c_void_p]
    lib.isprime.restype = ctypes.c_long
    lib.pari_init(16_000_000, 100_000)
    try:
        for _, _, _, _, p, q in rows:
            if any(lib.isprime(lib.strtoi(str(x).encode())) != 1 for x in (p,q)):
                raise ValueError("uncertified holdout label")
    finally:
        lib.pari_close()
    bench.write_table(file, " ".join(bench.FIELDS),
                      [(s,i,b,f"{n:x}",f"{p:x}",f"{q:x}") for s,i,b,n,p,q in rows])
    return bench.read_panel(file)


def paired(stage, policy, a, b, vals):
    keys = sorted(vals[a])
    if set(keys) != set(vals[b]) or len(keys) != 132:
        raise ValueError("incomplete comparison")
    for low in (72,96,100):
        strata = collections.defaultdict(list)
        for k in keys:
            if k[-1] >= low:
                strata[k[-1]].append((vals[a][k], vals[b][k]))
        observed = [x for group in strata.values() for x in group]
        x,y = map(statistics.mean, zip(*observed))
        rng = random.Random(196613 + low)
        ratios = []
        for _ in range(4000):
            sample = [rng.choice(g) for g in strata.values() for _ in g]
            u,v = map(sum,zip(*sample))
            ratios.append(u/v)
        ratios.sort()
        yield (stage,policy,f"{low}-104",len(observed),a,b,f"{x:.3f}",f"{y:.3f}",f"{x/y:.5f}",
               f"{ratios[99]:.5f}",f"{ratios[3899]:.5f}",sum(u>v for u,v in observed))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for k in ("stock_default","stock_balanced","fast_default","fast_balanced","trained",
              "training_inputs","pari","output"):
        ap.add_argument(k, type=Path)
    args = ap.parse_args()
    output = args.output
    output.mkdir()
    dev = bench.read_panel(bench.DEV)
    if bench.sha(bench.DEV) != bench.DEV_SHA:
        raise ValueError("development panel changed")
    with args.training_inputs.open() as data:
        training = {int(r["n_hex"],16) for r in csv.DictReader(data,delimiter="\t")}
    if len(training) != 350 or training & {int(r["n_hex"],16) for r in dev}:
        raise ValueError("training duplicate or overlap with validation")
    programs = {f"{m}_{p}":getattr(args,f"{m}_{p}").resolve() for m in ("stock","fast") for p in POLICIES}
    with (args.trained/"training.tsv").open() as src:
        logs = list(csv.DictReader(src,delimiter="\t"))
    tables = {r["search"]:args.trained/r["search"]/"siqs.tuning" for r in logs if r["status"]=="ok"}
    if not tables or any(bench.sha(tables[r["search"]])!=r["table_sha256"] for r in logs if r["status"]=="ok"):
        raise ValueError("missing or incorrect learned tables")
    frozen = {k:bench.sha(v) for k,v in (programs|tables).items()}
    all_runs, all_cases, comparisons, selected, validation = [], [], [], {}, {}
    for policy in POLICIES:
        arms = {"builtin":(programs["stock_"+policy],None)}
        arms.update({m:(programs["stock_"+policy],t) for m,t in tables.items()})
        data,runs = measure(dev,arms,policy)
        vals = medians(data)
        validation[policy] = {m:statistics.mean(xs.values()) for m,xs in vals.items()}
        selected[policy] = min(tables, key=validation[policy].get)
        all_cases.extend(("validation",*r) for r in data)
        all_runs.extend(("validation",*r) for r in runs)
        for m in tables:
            comparisons.extend(paired("validation",policy,"builtin",m,vals))
    with (output/"freeze.json").open("x") as out:
        json.dump(dict(sha256=frozen,holdout_seeds=SEEDS,selected=selected,
                       validation_means_us=validation,training_sha256=bench.sha(args.training_inputs),
                       harness_sha256=bench.sha(Path(__file__))),out,indent=2)
        out.write("\n")
    holdout=generate_holdout(args,training,output/"inputs.tsv")
    for policy in POLICIES:
        table=tables[selected[policy]]
        arms={m+"_"+t:(programs[m+"_"+policy], table if t=="trained" else None)
              for m in ("stock","fast") for t in ("builtin","trained")}
        data,runs = measure(holdout,arms,policy)
        vals = medians(data)
        for a,b in (("stock_builtin","stock_trained"),("stock_builtin","fast_builtin"),
                    ("stock_trained","fast_trained"),("stock_trained","fast_builtin"),
                    ("fast_builtin","fast_trained"),("stock_builtin","fast_trained")):
            comparisons.extend(paired("holdout",policy,a,b,vals))
        all_cases.extend(("holdout",*r) for r in data)
        all_runs.extend(("holdout",*r) for r in runs)
    if frozen != {k:bench.sha(v) for k,v in (programs|tables).items()}:
        raise ValueError("an executable or training table changed")
    with gzip.open(output/"cases.tsv.gz","xt") as out:
        w=csv.writer(out,delimiter="\t",lineterminator="\n")
        w.writerow("stage policy round order engine seed id bits fallback wall_ns cpu_ns".split())
        w.writerows(all_cases)
    bench.write_table(output/"runs.tsv","stage policy round order engine verified fallbacks process_wall_ns",all_runs)
    bench.write_table(output/"summary.tsv","stage policy bits inputs A B A_us B_us A_div_B ci_low ci_high B_wins",
                      comparisons)


if __name__ == "__main__":
    main()
