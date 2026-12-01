"""Interleaved warm serial extraction and A4 checks, one raw row per call."""
import argparse
import csv
import ctypes as c
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import time

HERE = Path(__file__).resolve().parent
MASK = 2**64 - 1
COUNTS = "families polys cands surv_cands full_rels lp1_rels lp2_rels lp2_splits lp_cycles deps_tested".split()


class Words(c.Structure):
    _fields_ = [("w", c.c_uint64 * 4)]

    @classmethod
    def from_int(cls, n):
        if not 0 < n < 2**256:
            raise ValueError(n)
        return cls((c.c_uint64 * 4)(*((n >> (64*i)) & MASK for i in range(4))))

    def number(self):
        return sum(x << (64*i) for i, x in enumerate(self.w))


class Stats(c.Structure):
    _fields_ = ([(key, c.c_uint64) for key in COUNTS] +
                [(key, c.c_uint32) for key in ("fb_size", "M", "n_tiles")] +
                [("mult_k", c.c_int32)] +
                [(key, c.c_double) for key in ("ms_sieve", "ms_eval", "ms_la")])


def bind(lib, name, args, result):
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, result
    return fn


class Solver:
    def __init__(self, name, path):
        self.name = name
        self.lib = c.CDLL(str(path.resolve()))
        self.ctx = None
        if name == "msiqs":
            self.solve = bind(self.lib, "measure_msiqs", [Words], Words)
        else:
            bind(self.lib, "vo_siqs208_global_init", [], None)()
            self.ctx = bind(self.lib, "vo_ctx208_create", [], c.c_void_p)()
            if not self.ctx:
                raise MemoryError(name)
            self.solve = bind(self.lib, "vo_siqs208_factor",
                              [c.c_void_p, Words, c.POINTER(Stats)], Words)
            self.destroy = bind(self.lib, "vo_ctx208_destroy", [c.c_void_p], None)

    def factor(self, n, want_stats):
        words = Words.from_int(n)
        if self.ctx:
            stats = Stats() if want_stats else None
            return self.solve(self.ctx, words, c.byref(stats) if stats else None).number(), stats
        return self.solve(words).number(), None

    def close(self):
        if self.ctx:
            self.destroy(self.ctx)


def inputs(holdout):
    rows = []
    for name in ("first", "second"):
        with (HERE / f"{name}.tsv").open() as f:
            for idx, r in enumerate(csv.DictReader(f, delimiter="\t")):
                rows.append((name, idx % 6, *(int(r[k]) for k in ("bits", "n", "p", "q"))))
    for line in holdout.read_text().splitlines():
        if line and not line.startswith("#"):
            bits, idx, n, p, q = map(int, line.split())
            if bits == 200:
                rows.append(("neon", idx, bits, n, p, q))
    if len(rows) != 46 or len({row[3] for row in rows}) != len(rows):
        raise ValueError("input manifest differs")
    return rows


def main():
    ap = argparse.ArgumentParser()
    for arg in ("build", "a4", "msiqs", "holdout", "output"):
        ap.add_argument("--"+arg, type=Path, required=True)
    args = ap.parse_args()
    paths = {s: args.build / f"libvo208_{s}.dylib" for s in ("base","chunk","direct")}
    paths["msiqs"] = args.msiqs
    meta = {"cpu": os.uname().machine, "libraries": {}}
    arms = []
    for name,path in paths.items():
        start = time.perf_counter_ns()
        arms.append(Solver(name,path))
        meta["libraries"][name] = {"init_ns": time.perf_counter_ns()-start,
                                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    a4 = bind(c.CDLL(str(args.a4.resolve())), "a4pair_verdict",
              [c.c_uint64,c.c_uint64], c.c_int)
    meta["a4_sha256"] = hashlib.sha256(args.a4.read_bytes()).hexdigest()
    rows = inputs(args.holdout)
    ref_counts = {}
    try:
        # An untimed pass checks the same relation counts without clocks in timed kernels.
        for panel,idx,bits,n,p,q in rows:
            for arm in arms:
                f, stats = arm.factor(n, True)
                if f not in (p,q) or n != p*q: raise ValueError((arm.name,n,f))
                if stats is not None:
                    counts = tuple(getattr(stats,k) for k in COUNTS)
                    if ref_counts.setdefault(n,counts) != counts:
                        raise ValueError(("relation count mismatch",arm.name,n,counts))
        with gzip.open(args.output,"wt",newline="") as f:
            w = csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow(["panel","idx","bits","n","rep","slot","arm","extraction_ns","complete_ns",
                        "p","q","a4_p","a4_q",*COUNTS])
            for rep in range(4):
                order = list(range(len(rows)))
                random.Random(9201041+rep).shuffle(order)
                for j in order:
                    panel,idx,bits,n,p,q = rows[j]
                    for slot in range(len(arms)):
                        arm = arms[(rep+j+slot)%len(arms)]
                        t0 = time.perf_counter_ns()
                        first,_ = arm.factor(n, False)
                        t1 = time.perf_counter_ns()
                        if first<=1 or first>=n: raise ValueError((n,first))
                        other,rem = divmod(n,first)
                        if rem or first*other != n: raise ValueError("bad reconstruction")
                        a,b = sorted((first,other))
                        if b.bit_length()>128: raise ValueError("factor outside A4 bridge")
                        va,vb = a4(a>>64,a&MASK),a4(b>>64,b&MASK)
                        if va not in (1,2) or vb not in (1,2): raise ValueError((a,b,va,vb))
                        t2 = time.perf_counter_ns()
                        if (a,b) != tuple(sorted((p,q))): raise ValueError("wrong factors")
                        w.writerow([panel,idx,bits,n,rep,slot,arm.name,t1-t0,t2-t0,
                                    a,b,va,vb,*(ref_counts[n] if arm.ctx else [""]*len(COUNTS))])
                f.flush()
                print(f"completed pass {rep+1}/4", flush=True)
        args.output.with_suffix(".json").write_text(json.dumps(meta,indent=2)+"\n")
    finally:
        for arm in arms: arm.close()


if __name__ == "__main__":
    main()
