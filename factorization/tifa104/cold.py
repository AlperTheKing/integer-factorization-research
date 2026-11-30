"""Measure one complete factorization per fresh service process."""
import argparse
import collections
import csv
import ctypes
import io
import itertools
import json
import os
from pathlib import Path
import random
import resource
import statistics
import subprocess
import sys
import tempfile
import time

import bench

HERE = Path(__file__).resolve().parent
SEEDS = (109211, 109223)
ENGINES = ("stock", "lazy", "balanced")
ORDERS = tuple(itertools.permutations(ENGINES))
METRICS = ("library_wall_ns", "library_cpu_ns", "process_wall_ns", "process_cpu_ns")


def pin(args):
    files = {e: getattr(args, e) for e in ENGINES}
    files.update({"cold_driver": Path(__file__), "bench_driver": HERE / "bench.py",
                  "sampler": bench.STUDY / "adic104/bench_inputs.py",
                  "primes": bench.STUDY / "lp104/inputs.py"})
    return dict(sha256={k: bench.sha(v) for k, v in files.items()}, seeds=list(SEEDS),
                ids_per_seed=33, rounds=len(ORDERS))


def freeze(args):
    with args.freeze.open("x") as out:
        json.dump(pin(args), out, indent=2)
        out.write("\n")


def cases():
    sys.path.insert(0, str(bench.STUDY / "adic104"))
    from bench_inputs import generate
    return [row for row in generate(SEEDS) if row[1] < 33]


def panel_text(data):
    out = io.StringIO()
    w = csv.writer(out, delimiter="\t", lineterminator="\n")
    w.writerow(bench.FIELDS)
    for seed, i, bits, n, p, q in data:
        w.writerow([seed, i, bits, f"{n:x}", f"{p:x}", f"{q:x}"])
    return out.getvalue()


def generate(args):
    rows = cases()
    products = {r[3] for r in rows}
    if len(products) != 66 or collections.Counter(r[2] for r in rows) != dict.fromkeys(range(72, 105), 2):
        raise ValueError("incorrect cold panel coverage")
    for source in bench.STUDY.glob("**/*inputs*.tsv"):
        if source.resolve() == args.panel.resolve():
            continue
        with source.open() as src:
            old = csv.DictReader((s for s in src if not s.startswith("#")), delimiter="\t")
            if old.fieldnames and "n_hex" in old.fieldnames:
                if any(int(r["n_hex"], 16) in products for r in old):
                    raise ValueError(f"overlap with {source.name}")
    pari = ctypes.CDLL(str(args.pari.resolve()))
    pari.pari_init.argtypes = [ctypes.c_size_t, ctypes.c_ulong]
    pari.strtoi.argtypes = [ctypes.c_char_p]
    pari.strtoi.restype = ctypes.c_void_p
    pari.isprime.argtypes = [ctypes.c_void_p]
    pari.isprime.restype = ctypes.c_long
    pari.pari_init(16_000_000, 100_000)
    try:
        for _, _, bits, n, p, q in rows:
            if not (1 < p < q and p*q == n and n.bit_length() == bits):
                raise ValueError("invalid ordered factorization")
            if any(pari.isprime(pari.strtoi(str(a).encode())) != 1 for a in (p, q)):
                raise ValueError("PARI rejected a factor")
    finally:
        pari.pari_close()
    with args.panel.open("x") as dst:
        dst.write(panel_text(rows))


def child_seconds():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def measure(args):
    oracle = cases()
    if args.panel.read_text() != panel_text(oracle):
        raise ValueError("holdout does not match the frozen sampler")
    programs = {e: getattr(args, e).resolve() for e in ENGINES}
    hdr = "\t".join(bench.FIELDS) + "\n"
    with args.panel.open() as src:
        data = list(csv.DictReader(src, delimiter="\t"))
    if args.out.exists():
        raise FileExistsError(args.out)
    measurements = []
    with tempfile.TemporaryDirectory() as work:
        env = dict(os.environ, OMP_NUM_THREADS="1", TIFA_TUNING_DIR=work)
        for rep in range(len(ORDERS)):
            indices = list(range(len(data)))
            random.Random(151007 + rep).shuffle(indices)
            for index in indices:
                expected = data[index]
                payload = (hdr + "\t".join(expected[k] for k in bench.FIELDS) + "\n").encode("ascii")
                for slot, engine in enumerate(ORDERS[(rep + index) % len(ORDERS)]):
                    cpu_start = child_seconds()
                    start = time.monotonic_ns()
                    proc = subprocess.run([programs[engine]], input=payload, capture_output=True,
                                          check=True, timeout=15, cwd=work, env=env)
                    wall_ns = time.monotonic_ns() - start
                    cpu_ns = round((child_seconds() - cpu_start) * 1e9)
                    output, = csv.DictReader(io.StringIO(proc.stdout.decode("ascii")), delimiter="\t")
                    if any(output[k] != expected[k] for k in bench.FIELDS):
                        raise ValueError((engine, "input or certified sorted factors differ"))
                    library_wall, library_cpu, fallback = (int(output[k]) for k in ("wall_ns", "cpu_ns", "fallback"))
                    if min(library_wall, library_cpu, wall_ns, cpu_ns) <= 0 or fallback not in (0, 1):
                        raise ValueError("invalid clocks or fallback")
                    measurements.append([rep, slot, engine, expected["seed"], expected["id"],
                                         expected["bits"], expected["n_hex"], fallback, library_wall,
                                         library_cpu, wall_ns, cpu_ns])
    if json.loads(args.freeze.read_text()) != pin(args):
        raise ValueError("a frozen file changed while timing")
    bench.write_table(args.out, "round order engine seed id bits n_hex fallback " + " ".join(METRICS),
                      measurements)


def summarize(args):
    with args.raw.open() as src:
        raw = list(csv.DictReader(src, delimiter="\t"))
    if len(raw) != 66 * len(ORDERS) * len(ENGINES):
        raise ValueError("incomplete measurement")
    print("metric\tinputs\tstock_us\tlazy_us\tbalanced_us\tstock_div_lazy\tci_low\tci_high\t"
          "balanced_div_lazy\tci_low\tci_high\tlazy_wins_vs_stock")
    for metric in METRICS:
        values = collections.defaultdict(lambda: collections.defaultdict(list))
        for r in raw:
            values[int(r["bits"]), r["n_hex"]][r["engine"]].append(int(r[metric]))
        strata = collections.defaultdict(list)
        for (width, _), engines in sorted(values.items()):
            if set(engines) != set(ENGINES) or any(len(v) != len(ORDERS) for v in engines.values()):
                raise ValueError("incomplete paired measurements")
            strata[width].append(tuple(statistics.median(engines[e]) for e in ENGINES))
        if {w: len(v) for w, v in strata.items()} != dict.fromkeys(range(72, 105), 2):
            raise ValueError("width frequencies differ")
        points = [v for group in strata.values() for v in group]
        stock, lazy, balanced = map(statistics.mean, zip(*points))
        rng = random.Random(151021)
        speed, comparison = [], []
        for _ in range(4000):
            sample = [rng.choice(group) for group in strata.values() for _ in group]
            a, b, c = map(sum, zip(*sample))
            speed.append(a / b)
            comparison.append(c / b)
        speed.sort()
        comparison.sort()
        print(f"{metric}\t{len(points)}\t{stock/1e3:.3f}\t{lazy/1e3:.3f}\t{balanced/1e3:.3f}\t"
              f"{stock/lazy:.5f}\t{speed[99]:.5f}\t{speed[3899]:.5f}\t"
              f"{balanced/lazy:.5f}\t{comparison[99]:.5f}\t{comparison[3899]:.5f}\t"
              f"{sum(a > b for a, b, _ in points)}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(required=True)
    for name, function in (("freeze", freeze), ("generate", generate), ("measure", measure),
                           ("summarize", summarize)):
        c = commands.add_parser(name)
        c.set_defaults(run=function)
        if name == "summarize":
            c.add_argument("raw", type=Path)
            continue
        for field in (*ENGINES, "freeze"):
            c.add_argument(field, type=Path)
        if name in ("generate", "measure"):
            c.add_argument("panel", type=Path)
            c.add_argument("pari" if name == "generate" else "out", type=Path)
    args = p.parse_args()
    if args.run in (generate, measure) and json.loads(args.freeze.read_text()) != pin(args):
        raise ValueError("source, executable or study design changed after freezing")
    args.run(args)


if __name__ == "__main__":
    main()
