"""Time the chunked early-prefix projection against the complete scalar solver."""

import argparse
from collections import defaultdict
import csv
import gzip
import io
import json
import os
from pathlib import Path
import random
import statistics
import subprocess

import bench
import ext_study
import square_tail as audit
import square_tail_stage as stage

HERE = Path(__file__).resolve().parent
ARMS = ("combined", "physical", "midpoint", "prepared")


def pieces(halves, spans):
    merged = []
    for i, lo, hi in sorted(spans):
        assert 0 <= lo < hi <= halves[i][1]
        if merged and merged[-1][0] == i:
            assert merged[-1][2] <= lo
            if merged[-1][2] == lo:
                merged[-1] = (i, merged[-1][1], hi)
                continue
        merged.append((i, lo, hi))
    result = []
    for i, lo, hi in merged:
        sign, _, d, a, b, c = halves[i]
        t = sign * d * lo
        b1, c1 = b + a*t, c + t*(2*b + a*t)
        assert b1*b1 - a*c1 == b*b - a*c
        for j in (0, (hi-lo)//2, hi-lo-1):
            z = d*(j if sign == 1 else -1-j)
            assert (a*z + 2*b1)*z + c1 == (a*(z+t) + 2*b)*(z+t) + c
        result.append((sign, hi-lo, d, a, b1, c1))
    return result


def prepare(a):
    ps, tables = stage.primes_and_tables()
    physical = {r["n_hex"]: int(r["paid_positions"]) for r in
                audit.records(HERE / "square_tail-stage-certificates.tsv")}
    result = []
    stats = []
    for line in a.plans.read_text().splitlines():
        tag, *fields = line.split()
        if tag == "C":
            hn, k, visits = fields
            n = int(hn, 16)
            k, visits = int(k), int(visits)
            halves, spans = [], []
        elif tag == "H":
            halves.append(tuple(map(int, fields)))
        elif tag == "S":
            spans.append(tuple(map(int, fields)))
        elif tag == "E":
            assert sum(hi-lo for _, lo, hi in spans) == visits
            datasets = {}
            for arm in ("physical", "midpoint"):
                left = physical[hn] if arm == "physical" else visits
                if arm == "physical":
                    ranges = []
                    for i, h in enumerate(halves):
                        if left:
                            size = min(left, h[1])
                            ranges.append((i, 0, size))
                            left -= size
                    assert left == 0
                else:
                    ranges = spans
                segments = pieces(halves, ranges)
                positions = sum(h[1] for h in segments)
                sched, marks = stage.schedule((k, None, segments), n, positions, ps, tables)
                checksum = sched.splitlines()[0].split()[2]
                data = [f"C {hn} {k} {checksum}", *("H " + " ".join(map(str, h)) for h in segments), "E", ""]
                datasets[arm] = "\n".join(data)
                if arm == "midpoint":
                    datasets["prepared"] = sched
                stats.append((hn, arm, positions, len(ranges), len(segments), marks, checksum))
            result.append((hn, datasets))
    assert set(dict(result)) == set(physical)
    with gzip.open(a.build / "frames.json.gz", "wt") as f:
        json.dump(dict(result), f)
    bench.write_table(a.out / "norm_chunks-marks.tsv", "n_hex order visits raw_spans merged_spans prime_hits checksum", stats)


def measure(a):
    cases = audit.records(HERE / "square_tail-stage-inputs.tsv")
    with gzip.open(a.build / "frames.json.gz", "rt") as f:
        frames = json.load(f)
    env = dict(os.environ, TIFA_TUNING_DIR=str(a.grid.parent), OMP_NUM_THREADS="1")
    obs = []
    rotations = [ARMS[i:] + ARMS[:i] for i in range(len(ARMS))]
    for rep, arms in enumerate(rotations + [order[::-1] for order in rotations]):
        seq = cases[::-1] if rep % 2 else cases[:]
        j = (7*rep) % len(seq)
        seq = seq[j:] + seq[:j]
        for arm in arms:
            if arm == "combined":
                output = subprocess.run([a.combined], input=ext_study.payload(seq), env=env, text=True,
                                        capture_output=True, check=True)
                assert not output.stderr
                rows = csv.DictReader(io.StringIO(output.stdout), delimiter="\t")
                for expected, got in zip(seq, rows, strict=True):
                    assert all(got[k] == expected[k] for k in bench.FIELDS) and got["fallback"] == "0"
                    obs.append((rep, arm, got["n_hex"], int(got["wall_ns"])))
            else:
                exe = a.marks if arm == "prepared" else a.project
                output = subprocess.run([exe], input="".join(frames[r["n_hex"]][arm] for r in seq),
                                        text=True, capture_output=True, check=True)
                for expected, line in zip(seq, output.stdout.splitlines(), strict=True):
                    hn, ns, _ = line.split()
                    assert hn == expected["n_hex"]
                    obs.append((rep, arm, hn, int(ns)))
    bench.write_table(a.out/"norm_chunks-times.tsv", "round arm n_hex wall_ns", obs)
    groups = defaultdict(list)
    for _, arm, hn, ns in obs:
        groups[hn,arm].append(ns)
    rows = []
    for control, arm in (("combined", "physical"), ("combined", "midpoint"), ("physical", "midpoint"),
                         ("combined", "prepared")):
        pairs = [tuple(statistics.median(groups[r["n_hex"], name])/1000 for name in (control, arm)) for r in cases]
        first, second = map(statistics.mean, zip(*pairs))
        rng = random.Random(612103)
        boot = []
        for _ in range(4999):
            sample = rng.choices(pairs, k=len(pairs))
            x,y = map(sum, zip(*sample))
            boot.append(x/y)
        boot.sort()
        rows.append((control,arm,len(cases),first,second,first/second,boot[124],boot[4874],
                     sum(y<x for x,y in pairs)))
    bench.write_table(a.out/"norm_chunks-time-summary.tsv",
                      "reference arm n reference_us arm_us ratio lo95 hi95 arm_faster", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "measure"))
    for key in ("plans", "build", "out", "grid", "combined", "project", "marks"):
        parser.add_argument(key, type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    args.build.mkdir(exist_ok=True)
    if args.action == "prepare":
        prepare(args)
    else:
        measure(args)
