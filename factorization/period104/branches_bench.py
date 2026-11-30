"""Measure complete portable MPQS services and check a separate byte-for-byte build."""
import argparse
import csv
import io
import os
import random
import statistics
import subprocess
import sys
from pathlib import Path

MODES = ("classic", "disabled", "1024", "4096", "32768", "tiny")
COLS = "seed id bits n_hex p_hex q_hex".split()


def payload(panel):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLS, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(panel)
    return buf.getvalue().encode("ascii")


def checked(command, mode, panel):
    result = subprocess.run(command, input=payload(panel), stdout=subprocess.PIPE, check=True, timeout=120)
    rows = list(csv.DictReader(io.StringIO(result.stdout.decode("ascii")), delimiter="\t"))
    for actual, expected in zip(rows, panel, strict=True):
        if actual["method"] != mode or any(actual[k] != expected[k] for k in COLS):
            raise ValueError((mode, expected, actual))
    return rows


def output(path, header, rows):
    with path.open("w") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def interval(ref, test):
    rng = random.Random(107099)
    ratios = []
    for _ in range(2000):
        draw = rng.choices(range(len(ref)), k=len(ref))
        ratios.append(sum(ref[i] for i in draw) / sum(test[i] for i in draw))
    ratios.sort()
    return ratios[49], ratios[1949]


def record_memory(manifest, commands, target):
    rows = []
    with manifest.open("rb") as src, open(os.devnull, "wb") as sink:
        actions = [(os.POSIX_SPAWN_DUP2, src.fileno(), 0), (os.POSIX_SPAWN_DUP2, sink.fileno(), 1)]
        for rep in range(2):
            for mode in (MODES if rep == 0 else MODES[::-1]):
                src.seek(0)
                cmd = list(map(str, commands[mode]))
                pid = os.posix_spawn(cmd[0], cmd, os.environ, file_actions=actions)
                _, status, usage = os.wait4(pid, 0)
                if os.waitstatus_to_exitcode(status) != 0:
                    raise ValueError(f"memory pass failed for {mode}")
                scale = 1 if sys.platform == "darwin" else 1024
                rows.append([rep, mode, usage.ru_maxrss * scale])
    output(target, ["round", "method", "peak_rss_bytes"], rows)


def run(args):
    with args.manifest.open() as f:
        panel = list(csv.DictReader(f, delimiter="\t"))
    keys = [r["n_hex"] for r in panel]
    if len(keys) != 132 or len(set(keys)) != 132:
        raise ValueError("unexpected panel")
    for r in panel:
        n, p, q = (int(r[k],16) for k in COLS[3:])
        if p*q != n or p >= q or n.bit_length() != int(r["bits"]):
            raise ValueError("invalid manifest")
    dst = args.output
    dst.mkdir(exist_ok=True, parents=True)
    if args.audit:
        data = []
        for mode in MODES[2:5]:
            for r in checked([args.build/"audit", mode], mode, panel):
                data.append([*(r[k] for k in COLS), mode, *(r[k] for k in
                             ("fallback","polys","bytes","poly_with_bundle","bundled_primes"))])
        output(dst/"branches-audit.tsv", [*COLS,"cap","fallback","polys","bytes","poly_with_bundle","bundled_primes"], data)
        return
    commands = {m: [args.build/"timed", m] for m in MODES[:-1]}
    commands["tiny"] = [args.tiny]
    times = {(m,k): [] for m in MODES for k in keys}
    for rep in range(6):
        order = list(reversed(panel)) if rep % 2 else panel[:]
        shift = 47 * rep % len(panel)
        order = order[shift:] + order[:shift]
        for mode in MODES[rep:] + MODES[:rep]:
            for r in checked(commands[mode], mode, order):
                times[mode,r["n_hex"]].append(tuple(int(r[k]) for k in ("wall_ns","cpu_ns","fallback")))
    raw, med = [], {}
    for r in panel:
        for m in MODES:
            wall,cpu,fb = zip(*times[m,r["n_hex"]])
            if len(wall)!=6 or len(set(fb))!=1 or min(*wall,*cpu)<=0:
                raise ValueError("missing or inconsistent samples")
            raw.append([*(r[k] for k in COLS), m, fb[0], ",".join(map(str,wall)), ",".join(map(str,cpu))])
            med[m,r["n_hex"]] = statistics.median(wall)/1000, statistics.median(cpu)/1000
    output(dst/"branches-runs.tsv", [*COLS,"method","fallback","wall_ns","cpu_ns"], raw)
    stats = []
    for seed in ["all", *sorted({r["seed"] for r in panel})]:
        subset = [r["n_hex"] for r in panel if seed=="all" or r["seed"]==seed]
        for m in MODES:
            wall,cpu = zip(*(med[m,k] for k in subset))
            direct = [med["classic",k][0] for k in subset]
            matched = [med["disabled",k][0] for k in subset]
            low,high = interval(matched,wall)
            vals = [statistics.mean(wall),statistics.mean(cpu),sum(direct)/sum(wall),
                    sum(matched)/sum(wall),low,high]
            stats.append([seed,m,len(subset),*(f"{v:.5f}" for v in vals)])
    output(dst/"branches-summary.tsv","seed method inputs mean_wall_us mean_cpu_us classic_ratio disabled_ratio paired_low paired_high".split(),stats)
    record_memory(args.manifest, commands, dst/"branches-rss.tsv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest","build","tiny","output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--audit", action="store_true")
    run(parser.parse_args())
