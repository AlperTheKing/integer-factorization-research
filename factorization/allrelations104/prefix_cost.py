"""Time the classical MPQS setup, polynomial generation and sieve through verified stopping indices."""
import argparse
import csv
import io
import random
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "adic104"))
from prefix_targets import MASK, OFFSET, PRIME

STAGES = ("classical", "setup", "polynomials", "paint")
HEADER = "seed id bits n_hex p_hex q_hex target positions multiplier digest".split()


def records(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def trajectories(path):
    polys = {}
    case = None
    with path.open() as stream:
        for line in stream:
            if line.startswith("I "):
                _, seed, ident, bits, n = line.split()
                if case is not None or n in polys:
                    raise ValueError("duplicate or overlapping trace")
                case = n
                polys[n] = ((int(seed), int(ident), int(bits)), [])
            elif line.startswith("P "):
                if case is None:
                    raise ValueError("missing input")
                fields = line.split(maxsplit=6)
                polys[case][1].append(tuple(map(int, fields[1:6])))
            elif line.startswith("Z "):
                if case is None or line.strip() != "Z 2" or not polys[case][1]:
                    raise ValueError("native run did not complete")
                case = None
    if case is not None or not polys:
        raise ValueError("incomplete trace")
    return polys


def make_row(label, trajectory, target):
    key, polys = trajectory
    if key != tuple(int(label[k]) for k in HEADER[:3]) or not 1 <= target <= len(polys):
        raise ValueError("stop outside the certified trajectory")
    n, p, q = (int(label[k], 16) for k in HEADER[3:6])
    if p >= q or p * q != n or n.bit_length() != key[2]:
        raise ValueError("invalid factor labels")
    count, digest, k = 0, OFFSET, polys[0][4]
    for values in polys[:target]:
        if values[4] != k:
            raise ValueError("multiplier changed during prefix")
        count += values[0]
        for value in values:
            digest = ((digest ^ (value & MASK)) * PRIME) & MASK
    return [*(label[field] for field in HEADER[:6]), target, count, k, f"{digest:016x}"]


def ratio_interval(baseline, candidate):
    rng = random.Random(105419)
    ratios = []
    for _ in range(4000):
        draw = rng.choices(range(len(baseline)), k=len(baseline))
        ratios.append(sum(baseline[i] for i in draw) / sum(candidate[i] for i in draw))
    ratios.sort()
    return ratios[99], ratios[3899]


def run(args):
    labels = {r["n_hex"]: r for r in records(args.labels)}
    polys = trajectories(args.trace)
    stops = {}
    for r in records(args.ledger):
        n, method = r["n_hex"], r.get("method", "unrestricted")
        if n not in polys or method not in args.methods:
            continue
        key = n, method
        if key in stops:
            raise ValueError("duplicate oracle stop")
        stops[key] = int(r["first_factor_poly"])
    if len(stops) != len(polys) * len(args.methods):
        raise ValueError("missing oracle stop or incorrect method name")
    requests, expected = [], []
    methods = ["first-polynomial", *args.methods]
    for i, (n, trajectory) in enumerate(polys.items()):
        for step in range(len(methods)):
            m = methods[(i + step) % len(methods)]
            target = 1 if m == "first-polynomial" else stops[n, m]
            requests.append(make_row(labels[n], trajectory, target))
            expected.extend((n, m, target, stage) for stage in STAGES)
    data = io.StringIO()
    wr = csv.writer(data, delimiter="\t", lineterminator="\n")
    wr.writerow(HEADER)
    wr.writerows(requests)
    process = subprocess.run([args.executable.resolve()], input=data.getvalue(), text=True,
                             stdout=subprocess.PIPE, check=True)
    observations = list(csv.DictReader(io.StringIO(process.stdout), delimiter="\t"))
    if len(observations) != len(expected):
        raise ValueError("missing timed calls")
    medians = {}
    with args.raw.open("w") as f:
        out = csv.DictWriter(f, ["policy", *observations[0]], delimiter="\t", lineterminator="\n")
        out.writeheader()
        for r, (n, m, target, stage) in zip(observations, expected):
            if (r["n_hex"], int(r["target"]), r["method"]) != (n, target, stage):
                raise ValueError("wrong native prefix")
            nanos = [list(map(int, r[k].split(","))) for k in ("wall_ns", "cpu_ns")]
            if any(len(v) != 6 or min(v) <= 0 for v in nanos):
                raise ValueError("missing measurement")
            medians[m, stage, n] = tuple(statistics.median(v) / 1000 for v in nanos)
            out.writerow({"policy": m, **r})
    with args.summary.open("w") as f:
        out = csv.writer(f, delimiter="\t", lineterminator="\n")
        out.writerow("policy stage inputs total_polynomials mean_wall_us mean_cpu_us reference_ratio ci_low ci_high".split())
        for m in methods:
            total = len(polys) if m == "first-polynomial" else sum(stops[n, m] for n in polys)
            ref = [medians[m, "classical", n][0] for n in polys]
            for stage in STAGES:
                wall, cpu = zip(*(medians[m, stage, n] for n in polys))
                low, high = ratio_interval(ref, wall)
                out.writerow([m, stage, len(polys), total, f"{statistics.mean(wall):.3f}",
                              f"{statistics.mean(cpu):.3f}", f"{sum(ref)/sum(wall):.4f}", f"{low:.4f}", f"{high:.4f}"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("labels", "trace", "ledger", "executable", "raw", "summary"):
        ap.add_argument(name, type=Path)
    ap.add_argument("methods", nargs="+", help="exact policy names in the oracle ledger")
    args = ap.parse_args()
    if len(set(args.methods)) != len(args.methods) or "first-polynomial" in args.methods:
        ap.error("repeated or reserved method name")
    run(args)
