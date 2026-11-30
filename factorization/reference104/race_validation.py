"""Time the fixed single-threaded exact validator on labeled synthetic products."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import random
import statistics
import subprocess
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 719911


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(args):
    lib = args.native / "libracenative.dylib"
    inputs = args.study / "race_join-inputs.tsv"
    freeze = json.loads((args.study / "race_join-freeze.json").read_text())
    for path in [inputs, lib]:
        assert freeze["hashes"][str(path)] == digest(path)
    with inputs.open() as f:
        items = list(csv.DictReader(f, delimiter="\t"))
    warm = [r for r in items if r["panel"] == "warm"]
    panel = [r for r in items if r["panel"] in {"c", "d"}]
    assert len(warm) == 12 and len(panel) == 288
    exe = args.out / "runner"
    src = HERE / "race_validation.rs"
    subprocess.run(["rustc", "--edition=2021", "-C", "opt-level=3",
                    "-C", "target-cpu=generic", "-C", "no-vectorize-loops",
                    "-C", "no-vectorize-slp", "-C", "panic=abort", "-L", f"native={args.native}",
                    "-C", f"link-arg=-Wl,-rpath,{args.native}", src, "-o", exe], check=True)
    plan = [(r, -1, side) for r in warm for side in ["p", "q"]]
    rng = random.Random(SEED)
    for rep in range(5):
        order = rng.sample(panel, len(panel))
        plan.extend((r, rep, "pq"[(int(r["idx"]) + rep) % 2]) for r in order)
    def job(r, side):
        other = "q" if side == "p" else "p"
        return f"{r['n_hex']} {r[side + '_hex']} {r[other + '_hex']}\n"
    commands = "".join(job(r, side) for r, _, side in plan)
    meta = dict(seed=SEED, repeats=5, warm_calls=24, rustc=subprocess.check_output(
        ["rustc", "--version"], text=True).strip(), schedule_sha256=hashlib.sha256(
            commands.encode()).hexdigest(), hashes={str(p): digest(p) for p in
            (src, Path(__file__), lib, inputs, exe)})
    (args.out / "race_validation-freeze.json").write_text(json.dumps(meta, indent=2) + "\n")
    result = subprocess.run([exe], input=commands, text=True, capture_output=True, check=True)
    times = list(map(int, result.stdout.splitlines()))
    assert len(times) == len(plan) and min(times) > 0
    with gzip.GzipFile(args.out / "race_validation-calls.tsv.gz", "wb", mtime=0) as raw:
        with io.TextIOWrapper(raw, newline="") as f:
            writer = csv.writer(f, delimiter="\t", lineterminator="\n")
            writer.writerow("panel bits shape idx n_hex q_bits rep given validation_ns".split())
            for (r, rep, side), ns in zip(plan, times):
                if rep >= 0:
                    writer.writerow([r[k] for k in ("panel", "bits", "shape", "idx", "n_hex")] +
                                    [int(r["q_hex"], 16).bit_length(), rep, side, ns])


def summarize(args):
    replayed = defaultdict(list)
    keys = defaultdict(set)
    with gzip.open(args.out / "race_validation-calls.tsv.gz", "rt") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            n, bits, shape, qb = r["n_hex"], r["bits"], r["shape"], int(r["q_bits"])
            replayed[n].append((r["given"], int(r["validation_ns"])))
            for scope in ("all", f"bits={bits}", shape, f"{bits}/{shape}", f"qbits={qb}",
                          "qbits<=64" if qb <= 64 else "qbits>64"):
                keys[scope].add(n)
    assert len(replayed) == 288 and all(len(v) == 5 for v in replayed.values())
    full = defaultdict(lambda: defaultdict(list))
    with gzip.open(args.study / "race_join-calls.tsv.gz", "rt") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["arm"] in {"prior_switch", "retained2"}:
                full[r["arm"]][r["n_hex"]].append(int(r["wall_ns"]))
    assert all(set(v) == set(replayed) and all(len(t) == 4 for t in v.values()) for v in full.values())
    median = statistics.median
    with (args.out / "race_validation-summary.tsv").open("w", newline="") as f:
        out = csv.writer(f, delimiter="\t", lineterminator="\n")
        out.writerow(("scope inputs validate_us given_p_us given_q_us prior_switch_us "
                      "retained2_us prior_switch_to_validation retained2_to_validation").split())
        for scope, group in keys.items():
            def mean_us(values):
                return statistics.mean(values) / 1000
            cost = mean_us(median(t for _, t in replayed[n]) for n in group)
            orientations = [mean_us(median(t for s, t in replayed[n] if s == side) for n in group)
                            for side in ("p", "q")]
            solvers = [mean_us(median(full[arm][n]) for n in group) for arm in ("prior_switch", "retained2")]
            out.writerow([scope, len(group)] + [f"{v:.5f}" for v in
                         [cost, *orientations, *solvers, *(v / cost for v in solvers)]])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["run", "summarize"])
    ap.add_argument("--native", type=Path, default=Path("/private/tmp/shape-race-build-01"))
    ap.add_argument("--study", type=Path, default=Path("/private/tmp/shape-race-confirm-01"))
    ap.add_argument("--out", type=Path, default=Path("/private/tmp/shape-race-validation-01"))
    args = ap.parse_args()
    if args.action == "run":
        args.out.mkdir(exist_ok=True)
        replay(args)
    summarize(args)
