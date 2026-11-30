"""Test switching between two complete factoring policies using past answers only."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import itertools
import json
import math
import os
from pathlib import Path
import random
import statistics
import subprocess
import time

from hybrid_range_study import HERE, Cert, bench, table, write
from joint_holdout import GRID_SHA

WIDTHS = (96, 112, 128)
LIMITS = {96: 13, 112: 14, 128: 15}
SEEDS = (319801, 319817, 319829, 319849)
ARMS = ("general", "sieve", "hybrid")
REGIMES = ("balanced", "mixed", "shift")
TRIALS = tuple(itertools.permutations(ARMS))
STREAM_SIZE = 48


def make_panel(pari):
    rows = []
    cert = Cert(pari)
    try:
        for w, seed, regime in itertools.product(WIDTHS, SEEDS, REGIMES):
            rng = random.Random(f"history-stream:{w}:{seed}:{regime}")
            def mixed(size):
                small = [20, 26, 32, w//2] * (size//4)
                rng.shuffle(small)
                return small
            if regime == "balanced":
                sizes = [w//2]*STREAM_SIZE
            elif regime == "mixed":
                sizes = mixed(STREAM_SIZE)
            else:
                half = STREAM_SIZE//2
                uniform = [w//2]*half
                varied = mixed(half)
                sizes = uniform + varied if SEEDS.index(seed) % 2 == 0 else varied + uniform
            def prime(bits):
                while True:
                    x = (1 << (bits-1)) | rng.getrandbits(bits-1) | 1
                    if cert.prime(x):
                        return x
            for idx, small in enumerate(sizes):
                while True:
                    p, q = sorted((prime(small), prime(w-small)))
                    n = p*q
                    if p < q and n.bit_length() == w:
                        break
                rows.append(dict(bits=w, seed=seed, regime=regime, idx=idx, n_hex=f"{n:x}",
                                 p_hex=f"{p:x}", q_hex=f"{q:x}"))
    finally:
        cert.close()
    keys = {r['n_hex'] for r in rows}
    assert len(keys) == len(rows) == len(WIDTHS)*len(SEEDS)*len(REGIMES)*STREAM_SIZE
    for path in HERE.parent.glob("**/*inputs*.tsv"):
        if path.name == "history_switch-inputs.tsv":
            continue
        with path.open() as f:
            saved = csv.DictReader((s for s in f if not s.startswith("#")), delimiter="\t")
            if saved.fieldnames and 'n_hex' in saved.fieldnames:
                assert not any(r['n_hex'].lower().removeprefix('0x') in keys for r in saved), path
    return rows


def check_thresholds():
    costs = defaultdict(dict)
    for r in table(HERE / "sieve_switch-shape-summary.tsv"):
        costs[int(r["bits"])][r["shape"]] = float(r["general_us"])-float(r["sieve_us"])
    for w, cell in costs.items():
        gain = cell["balanced"]
        loss = max(-v for k, v in cell.items() if k != "balanced")
        assert math.floor(16 * loss / (loss+gain)) + 1 == LIMITS[w]


def solve(a, arm, rows):
    w = int(rows[0]["bits"])
    tuning = a.grid.parent if w == 96 else a.build/"empty"
    env = dict(os.environ, TIFA_TUNING_DIR=str(tuning), OMP_NUM_THREADS="1")
    data = "".join(r["n_hex"]+"\n" for r in rows)
    return subprocess.run([a.build/"runner", a.build, arm, a.build/"arms.cfg"], input=data,
                          env=env, capture_output=True, text=True, check=True, timeout=30).stdout


def verify(arm, rows, result):
    seen = []
    history = [False]*16
    for r, line in zip(rows, result.splitlines(), strict=True):
        n, name, p, q, fb, ns = line.split()
        w = int(r["bits"])
        expected = ("sieve" if sum(history) >= LIMITS[w] else "general") if arm == "hybrid" else arm
        assert (n,p,q,name) == (r["n_hex"],r["p_hex"],r["q_hex"],expected)
        assert int(n,16) == int(p,16)*int(q,16) and int(ns)>0 and fb in ("0","1")
        history = history[1:] + [int(p,16).bit_length()==int(q,16).bit_length()]
        seen.append(dict(n_hex=n,route=name,p_hex=p,q_hex=q,fallback=int(fb),wall_ns=int(ns)))
    return seen


def serial(a, groups):
    obs = []
    for rep, order in enumerate(TRIALS):
        stream_ids = sorted(groups)
        random.Random(331181+rep).shuffle(stream_ids)
        for i, key in enumerate(stream_ids):
            for slot in range(len(order)):
                # Offset by a stable stream index, so each stream visits all six permutations.
                shift = sorted(groups).index(key) % len(order)
                arm = order[(slot+shift) % len(order)]
                for row in verify(arm, groups[key], solve(a,arm,groups[key])):
                    obs.append(dict(rep=rep,slot=slot,arm=arm,**row))
    write(a.out/"history_switch-calls.tsv.gz",obs)


def batch(a, groups):
    pool = [g for key,g in sorted(groups.items()) if key[2] != "shift"]
    # Two methods and two process counts. Each Williams order is used twice.
    settings = [(m,k) for m in ("general","hybrid") for k in (1,6)]
    orders = [(0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1)]*2
    obs = []
    for rep, order in enumerate(orders):
        streams = random.Random(331313+rep).sample(pool,len(pool))
        for slot, j in enumerate(order):
            arm, workers = settings[j]
            start = time.perf_counter_ns()
            if workers == 1:
                outs = [solve(a,arm,g) for g in streams]
            else:
                with ThreadPoolExecutor(max_workers=workers) as ex:
                    outs = list(ex.map(lambda g:solve(a,arm,g),streams))
            wall = time.perf_counter_ns()-start
            n = 0
            for rows, output in zip(streams,outs,strict=True):
                verified = verify(arm, rows, output)
                assert all(x['fallback']==0 for x in verified)
                n += len(verified)
            obs.append(dict(rep=rep,slot=slot,workers=workers,arm=arm,inputs=n,batch_ns=wall))
    write(a.out/"history_switch-batch.tsv",obs)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase",choices=("freeze","serial","batch"))
    for v in ("build","grid","pari","out"):
        p.add_argument(v,type=lambda value:Path(value).resolve())
    a=p.parse_args()
    check_thresholds()
    assert bench.sha(a.grid)==GRID_SHA
    manifest=a.out/"history_switch-inputs.tsv"
    pin=a.out/"history_switch-freeze.json"
    if a.phase=="freeze":
        a.out.mkdir()
        write(manifest,make_panel(a.pari))
    meta=dict(widths=WIDTHS,seeds=SEEDS,stream_size=STREAM_SIZE,regimes=REGIMES,
              thresholds=LIMITS,prior="16 nonbalanced outcomes at the start of each independent stream",
              primary="equal stable balanced and 25%-balanced mixed streams; mean of per-input median complete times vs each fixed arm",
              stress="separate 48-input streams with change at index 24; both directions by seed parity",
              interval="4000 resamples of whole streams within width and regime; timing repeatability only for batch",
              build=json.loads((a.build/"build.json").read_text()),study=bench.sha(Path(__file__)),
              grid=GRID_SHA,training=bench.sha(HERE/"sieve_switch-shape-summary.tsv"),manifest=bench.sha(manifest),
              serial_orders=TRIALS,batch="1/6 concurrent streams, general and hybrid, 8 matched rounds")
    if a.phase=="freeze":
        pin.write_text(json.dumps(meta,indent=2)+"\n")
        return
    assert json.loads(pin.read_text())==json.loads(json.dumps(meta))
    for name,sha in meta['build'].items():
        path = HERE/name if name.endswith(('.py','.rs')) else a.build/name
        assert bench.sha(path)==sha,path
    groups=defaultdict(list)
    for r in table(manifest):
        groups[int(r["bits"]),int(r["seed"]),r["regime"]].append(r)
    assert all(len(v)==STREAM_SIZE for v in groups.values())
    if a.phase=="serial":
        serial(a, groups)
    else:
        batch(a, groups)


if __name__ == "__main__":
    main()
