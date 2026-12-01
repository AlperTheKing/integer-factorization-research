"""Warm, single-worker comparison on the fixed 130-bit fixture manifest."""
import argparse
import csv
import ctypes as c
import gzip
import hashlib
import json
from pathlib import Path
import platform
import random
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "measure"))
from run import bind, MASK, Stats, Words


class Entry:
    def __init__(self, name, path):
        self.name = name
        self.lib = c.CDLL(str(path.resolve()))
        self.ctx = None
        if name.startswith("sieve"):
            bind(self.lib, "vo_siqs208_global_init", [], None)()
            self.ctx = bind(self.lib, "vo_ctx208_create", [], c.c_void_p)()
            self.destroy = bind(self.lib, "vo_ctx208_destroy", [c.c_void_p], None)
            solve = bind(self.lib, "vo_siqs208_factor", [c.c_void_p, Words, c.POINTER(Stats)], Words)
            self.call = lambda n: solve(self.ctx, n, None)
        elif name.startswith("full"):
            self.ctx = bind(self.lib, "width_vo_create", [], c.c_void_p)()
            self.destroy = bind(self.lib, "width_vo_destroy", [c.c_void_p], None)
            solve = bind(self.lib, "width_vo_factor", [c.c_void_p, Words], Words)
            self.call = lambda n: solve(self.ctx, n)
        elif name == "flint":
            bind(self.lib, "width130_flint_init", [], None)()
            self.call = bind(self.lib, "width130_flint_factor", [Words], Words)
        elif name == "tifa":
            self.call = bind(self.lib, "width130_tifa_factor", [Words], Words)
        else:
            self.call = bind(self.lib, "measure_msiqs", [Words], Words)
        if name.startswith(("sieve", "full")) and not self.ctx:
            raise MemoryError(name)

    def close(self):
        if self.ctx:
            self.destroy(self.ctx)


def measure(arm, n, a4):
    start = perf_counter_ns()
    factor = arm.call(Words.from_int(n)).number()
    split = perf_counter_ns()
    p, q, vp, vq = 0, 0, 0, 0
    if 1 < factor < n:
        other, rem = divmod(n, factor)
        if rem == 0 and other * factor == n:
            p, q = sorted((factor, other))
            if q.bit_length() <= 128:
                vp, vq = a4(p >> 64, p & MASK), a4(q >> 64, q & MASK)
    end = perf_counter_ns()
    return p, q, vp, vq, split-start, end-start


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("vo-scalar", "vo-default", "flint", "tifa", "msiqs", "a4"):
        parser.add_argument("--" + key, required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--inputs", type=Path, default=HERE / "inputs.tsv")
    parser.add_argument("--protocol", type=Path, default=HERE / "protocol.md")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    paths = {"sieve_scalar": args.vo_scalar, "sieve_default": args.vo_default,
             "full_scalar": args.vo_scalar, "full_default": args.vo_default,
             "flint": args.flint, "tifa": args.tifa, "msiqs": args.msiqs}
    meta = {"platform": platform.platform(), "python": platform.python_version(),
            "sha256": {key: hashlib.sha256(path.read_bytes()).hexdigest()
                       for key, path in {**paths, "a4": args.a4, "inputs": args.inputs,
                                         "protocol": args.protocol}.items()}}
    arms = [Entry(name, path) for name, path in paths.items()]
    a4 = bind(c.CDLL(str(args.a4.resolve())), "a4pair_verdict", [c.c_uint64, c.c_uint64], c.c_int)
    with args.inputs.open() as f:
        fixtures = [(r["panel"], *(int(r[k]) for k in ("width", "idx", "n", "p", "q")))
                    for r in csv.DictReader(f, delimiter="\t")]
    warm, *rows = fixtures
    if warm[0] != "warm" or len(rows) != 60:
        raise ValueError("incomplete fixture manifest")
    try:
        for arm in arms:
            p, q, vp, vq, _, _ = measure(arm, warm[3], a4)
            if (p, q) != warm[4:] or vp not in (1, 2) or vq not in (1, 2):
                raise ValueError(("warm-up", arm.name, p, q, vp, vq))
        with gzip.open(args.out / "calls.tsv.gz", "wt", newline="") as out:
            writer = csv.writer(out, delimiter="\t", lineterminator="\n")
            writer.writerow(("panel", "width", "idx", "rep", "slot", "arm", "p", "q", "a4_p", "a4_q",
                             "ok", "extraction_ns", "full_ns"))
            for rep in range(3):
                rng = random.Random(881104 + rep)
                order = rows.copy()
                rng.shuffle(order)
                for panel, width, idx, n, expected_p, expected_q in order:
                    arm_order = arms.copy()
                    rng.shuffle(arm_order)
                    for slot, arm in enumerate(arm_order):
                        p, q, vp, vq, extraction, full = measure(arm, n, a4)
                        ok = (p, q) == (expected_p, expected_q) and vp in (1, 2) and vq in (1, 2)
                        writer.writerow((panel, width, idx, rep, slot, arm.name, p, q, vp, vq,
                                         int(ok), extraction, full))
                out.flush()
                print(f"Completed pass {rep+1}/3", flush=True)
    finally:
        for arm in arms:
            arm.close()
    (args.out / "build.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
