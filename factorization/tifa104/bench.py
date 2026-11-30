"""Freeze, generate and compare complete single-input TIFA services on synthetic panels."""
import argparse
import collections
import csv
import ctypes
import hashlib
import io
import json
import os
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
DEV = STUDY / "reference104" / "replication-inputs.tsv"
DEV_SHA = "97e815a1d33d31a598a565662ba4d9bc2d86e22ac727ee97c131651fb1a564b9"
SEEDS = (108211, 108223)
ROUNDS = 8
FIELDS = "seed id bits n_hex p_hex q_hex".split()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_panel(path):
    with path.open() as inputs:
        reader = csv.DictReader(inputs, delimiter="\t")
        if reader.fieldnames != FIELDS:
            raise ValueError("unexpected panel columns")
        panel = list(reader)
    by_width = collections.Counter()
    for row in panel:
        n, p, q = (int(row[k], 16) for k in ("n_hex", "p_hex", "q_hex"))
        if not 1 < p < q or p * q != n or n.bit_length() != int(row["bits"]):
            raise ValueError("incorrect factor labels or width")
        by_width[n.bit_length()] += 1
    if len({r["n_hex"] for r in panel}) != 132 or by_width != dict.fromkeys(range(72, 105), 4):
        raise ValueError("expected four distinct products of each width from 72 to 104")
    return panel


def hashes(args):
    return {k: sha(getattr(args, k)) for k in ("stock", "candidate")}


def freeze(args):
    if sha(DEV) != DEV_SHA:
        raise ValueError("unexpected development panel")
    info = dict(sha256=hashes(args), dev_sha256=DEV_SHA,
                holdout_seeds=SEEDS, rounds=ROUNDS, harness_sha256=sha(Path(__file__)))
    with args.file.open("x") as out:
        json.dump(info, out, indent=2)
        out.write("\n")


def check_freeze(args):
    info = json.loads(args.file.read_text())
    if (info["sha256"] != hashes(args) or info["dev_sha256"] != sha(DEV)
            or tuple(info["holdout_seeds"]) != SEEDS or info["rounds"] != ROUNDS
            or info["harness_sha256"] != sha(Path(__file__))):
        raise ValueError("a frozen executable, harness or protocol field changed")


def generated_cases():
    from importlib.util import module_from_spec, spec_from_file_location
    # bench_inputs.py imports its original prime sampling helper by relative search path.
    spec = spec_from_file_location("adic_bench_inputs", STUDY / "adic104" / "bench_inputs.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.generate(SEEDS)


def generate(args):
    check_freeze(args)
    cases = generated_cases()
    known = {int(r["n_hex"], 16) for r in read_panel(DEV)}
    for path in STUDY.glob("**/*inputs*.tsv"):
        if path.resolve() == args.output.resolve():
            continue
        with path.open() as src:
            old = csv.DictReader((s for s in src if not s.startswith("#")), delimiter="\t")
            if old.fieldnames and "n_hex" in old.fieldnames:
                known.update(int(r["n_hex"], 16) for r in old)
    if any(n in known for _, _, _, n, _, _ in cases):
        raise ValueError("holdout overlaps an earlier panel")
    pari = ctypes.CDLL(str(args.pari.resolve()))
    pari.pari_init.argtypes = [ctypes.c_size_t, ctypes.c_ulong]
    pari.strtoi.argtypes = [ctypes.c_char_p]
    pari.strtoi.restype = ctypes.c_void_p
    pari.isprime.argtypes = [ctypes.c_void_p]
    pari.isprime.restype = ctypes.c_long
    pari.pari_init(16_000_000, 100_000)
    try:
        for _, _, _, _, p, q in cases:
            if any(pari.isprime(pari.strtoi(str(a).encode())) != 1 for a in (p, q)):
                raise ValueError("PARI failed to certify a factor label")
    finally:
        pari.pari_close()
    with args.output.open("x") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(FIELDS)
        for seed, i, bits, n, p, q in cases:
            writer.writerow([seed, i, bits, f"{n:x}", f"{p:x}", f"{q:x}"])
    read_panel(args.output)


def write_table(path, header, rows):
    with path.open("x") as dest:
        w = csv.writer(dest, delimiter="\t", lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


def bench(args):
    panel = read_panel(args.panel)
    is_dev = sha(args.panel) == DEV_SHA
    if args.file:
        check_freeze(args)
    if not is_dev:
        if not args.file or {int(r["seed"]) for r in panel} != set(SEEDS):
            raise ValueError("holdout timing requires the frozen executable hashes and seeds")
        expected = [[str(seed), str(i), str(w), f"{n:x}", f"{p:x}", f"{q:x}"]
                    for seed, i, w, n, p, q in generated_cases()]
        if [[r[k] for k in FIELDS] for r in panel] != expected:
            raise ValueError("holdout differs from the frozen generator output")
    casefile = Path(str(args.prefix) + "-cases.tsv")
    runfile = Path(str(args.prefix) + "-runs.tsv")
    if casefile.exists() or runfile.exists():
        raise FileExistsError("choose a new output prefix")
    binaries = {k: getattr(args, k).resolve() for k in ("stock", "candidate")}
    pinned = hashes(args)
    cases, runs = [], []
    with tempfile.TemporaryDirectory() as work:
        env = dict(os.environ, OMP_NUM_THREADS="1", TIFA_TUNING_DIR=work)
        for rep in range(ROUNDS):
            order = panel[::-1] if rep % 2 else panel[:]
            shift = 47 * rep % len(order)
            order = order[shift:] + order[:shift]
            data = io.StringIO()
            writer = csv.DictWriter(data, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(order)
            payload = data.getvalue().encode("ascii")
            engines = ("stock", "candidate") if rep % 2 == 0 else ("candidate", "stock")
            for slot, engine in enumerate(engines):
                start = time.monotonic_ns()
                result = subprocess.run([binaries[engine]], input=payload, capture_output=True,
                                        cwd=work, env=env, check=True, timeout=90)
                elapsed = time.monotonic_ns() - start
                got = list(csv.DictReader(io.StringIO(result.stdout.decode("ascii")), delimiter="\t"))
                fallbacks = 0
                for seq, (r, expected) in enumerate(zip(got, order, strict=True)):
                    if any(r[k] != expected[k] for k in FIELDS):
                        raise ValueError((engine, rep, seq, "input or sorted prime labels disagree"))
                    wall, cpu, fallback = (int(r[k]) for k in ("wall_ns", "cpu_ns", "fallback"))
                    if fallback not in (0, 1) or wall <= 0 or cpu <= 0:
                        raise ValueError("invalid service timing or fallback count")
                    cases.append([rep, slot, engine, seq, r["seed"], r["id"], r["bits"],
                                  r["n_hex"], fallback, wall, cpu])
                    fallbacks += fallback
                runs.append([rep, slot, engine, len(got), fallbacks, elapsed, pinned[engine]])
    if pinned != hashes(args):
        raise ValueError("executable was modified during measurement")
    write_table(casefile, "round order engine seq seed id bits n_hex fallback wall_ns cpu_ns", cases)
    write_table(runfile, "round order engine verified fallbacks process_wall_ns executable_sha256", runs)


def summarize(args):
    pairs = collections.defaultdict(lambda: collections.defaultdict(list))
    with args.cases.open() as data:
        for r in csv.DictReader(data, delimiter="\t"):
            pairs[int(r["bits"]), r["n_hex"]][r["engine"]].append(int(r["wall_ns"]))
    by_width = collections.defaultdict(list)
    for (bits, n), values in sorted(pairs.items()):
        if set(values) != {"stock", "candidate"} or any(len(xs) != ROUNDS for xs in values.values()):
            raise ValueError(f"incomplete pair for {n}")
        by_width[bits].append(tuple(statistics.median(values[e]) for e in ("stock", "candidate")))
    if {k: len(v) for k, v in by_width.items()} != dict.fromkeys(range(72, 105), 4):
        raise ValueError("panel mismatch")
    print("bits\tinputs\tstock_us\tcandidate_us\tstock_div_candidate\tci_low\tci_high\tcandidate_wins")
    for lo in (72, 96, 100):
        widths = [v for k, v in by_width.items() if k >= lo]
        sample = [v for width in widths for v in width]
        old, new = map(statistics.mean, zip(*sample))
        rng = random.Random(196613 + lo)
        ratios = []
        for _ in range(4000):
            bootstrap = [rng.choice(width) for width in widths for _ in width]
            a, b = map(sum, zip(*bootstrap))
            ratios.append(a / b)
        ratios.sort()
        print(f"{lo}-104\t{len(sample)}\t{old/1000:.3f}\t{new/1000:.3f}\t{old/new:.5f}\t"
              f"{ratios[99]:.5f}\t{ratios[3899]:.5f}\t{sum(a > b for a, b in sample)}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="action", required=True)
    for name, function in (("freeze", freeze), ("generate", generate), ("time", bench),
                           ("summarize", summarize)):
        cmd = commands.add_parser(name)
        cmd.set_defaults(run=function)
        if name == "summarize":
            cmd.add_argument("cases", type=Path)
            continue
        cmd.add_argument("stock", type=Path)
        cmd.add_argument("candidate", type=Path)
        if name in ("freeze", "generate"):
            cmd.add_argument("file", type=Path)
        if name == "generate":
            cmd.add_argument("pari", type=Path)
            cmd.add_argument("output", type=Path)
        if name == "time":
            cmd.add_argument("panel", type=Path)
            cmd.add_argument("prefix", type=Path)
            cmd.add_argument("--file", type=Path)
    args = p.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
