"""Build and run the certified gate on the frozen 130/160-bit research panel."""
import argparse
import csv
import ctypes as c
import hashlib
import itertools
from pathlib import Path
import random
import statistics
import sys
import tempfile
import time

from build import build, digest, HERE

MEASURE = HERE.parents[1] / "measure"
sys.path.insert(0, str(MEASURE))
from run import COUNTS, MASK, Solver, bind

ARMS = ("stock", "retain", "certificate")
PASS_ORDERS = tuple(itertools.permutations(ARMS))
INPUT_SHA = "1881850b9d5b2997df3642e9c1c4e6d6758a2e4eadcc8010d2632374e9ecb570"
A4_SHA = "53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae"


def labels():
    manifest = MEASURE / "gate_inputs.tsv"
    assert digest(manifest) == INPUT_SHA
    with manifest.open() as f:
        rows = [tuple(int(row[k]) for k in ("bits", "idx", "n", "p", "q"))
                for row in csv.DictReader(f, delimiter="\t") if int(row["bits"]) in (130, 160)]
    assert len(rows) == 16 and len(set(r[2] for r in rows)) == 16
    return rows


def audit(tmp, rows):
    arms = {name: Solver(name, tmp / (name + "_audit.dylib")) for name in ARMS}
    try:
        with (HERE / "work.tsv").open("w") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow(["bits", "idx", "arm", *COUNTS, "would_reject", "cert_reject",
                        "a_or_small", "square", "unsafe_score", "weak_bound", "relation_sha256"])
            for bits, index, n, p, q in rows:
                streams = {}
                for name, solver in arms.items():
                    start = bind(solver.lib, "cert_audit_open", [c.c_char_p], None)
                    stop = bind(solver.lib, "cert_audit_close", [c.POINTER(c.c_uint64)], None)
                    path = tmp / (name + ".bin")
                    counts = (c.c_uint64 * 6)()
                    start(bytes(path))
                    result, st = solver.factor(n, True)
                    stop(counts)
                    assert result in (p, q) and n == p * q
                    streams[name] = path.read_bytes()
                    if name == "certificate":
                        assert sum(counts[:5]) == counts[5]
                    w.writerow([bits, index, name, *(getattr(st, k) for k in COUNTS), counts[5],
                                *(list(counts[:5]) if name == "certificate" else [""] * 5),
                                hashlib.sha256(streams[name]).hexdigest()])
                assert streams["certificate"] == streams["retain"], (bits, index)
    finally:
        for solver in arms.values():
            solver.close()


def timed(tmp, a4path, rows):
    arms = {name: Solver(name, tmp / (name + ".dylib")) for name in ARMS}
    a4 = bind(c.CDLL(str(a4path.resolve())), "a4pair_verdict",
              [c.c_uint64, c.c_uint64], c.c_int)
    times = {}
    try:
        # Warm the actual uninstrumented libraries and A4 before the repeated panel.
        for name, solver in arms.items():
            for bits, index, n, p, q in rows:
                a, _ = solver.factor(n, False)
                assert a in (p, q)
                assert all(a4(v >> 64, v & MASK) in (1, 2) for v in (p, q))
        with (HERE / "calls.tsv").open("w") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow(["bits", "idx", "pass", "slot", "arm", "extraction_ns", "complete_ns",
                        "a4_p", "a4_q"])
            for rep in range(len(PASS_ORDERS)):
                indices = list(range(len(rows)))
                random.Random(3950128 + rep).shuffle(indices)
                for j in indices:
                    bits, index, n, p, q = rows[j]
                    for slot, name in enumerate(PASS_ORDERS[(rep + j) % len(PASS_ORDERS)]):
                        t0 = time.perf_counter_ns()
                        a, _ = arms[name].factor(n, False)
                        t1 = time.perf_counter_ns()
                        assert 1 < a < n
                        b, r = divmod(n, a)
                        assert r == 0 and a * b == n
                        a, b = sorted((a, b))
                        va, vb = (a4(v >> 64, v & MASK) for v in (a, b))
                        assert va in (1, 2) and vb in (1, 2)
                        t2 = time.perf_counter_ns()
                        assert (a, b) == (p, q)
                        times.setdefault((bits, index, name), []).append(t2 - t0)
                        w.writerow([bits, index, rep, slot, name, t1 - t0, t2 - t0, va, vb])
    finally:
        for solver in arms.values():
            solver.close()
    with (HERE / "summary.tsv").open("w") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["bits", "arm", "mean_median_complete_ms", "ratio_vs_stock", "delta_vs_stock_ms"])
        for bits in (130, 160):
            means = {arm: statistics.mean(statistics.median(times[bits, i, arm]) for i in range(8))
                     / 1e6 for arm in ARMS}
            for arm in ARMS:
                w.writerow([bits, arm, f"{means[arm]:.5f}", f"{means[arm]/means['stock']:.4f}",
                            f"{means[arm]-means['stock']:.5f}"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vo_source", type=Path)
    parser.add_argument("a4", type=Path)
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    assert digest(args.a4) == A4_SHA
    rows = labels()
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        build(args.vo_source.resolve(), tmp)
        audit(tmp, rows)
        if not args.audit_only:
            timed(tmp, args.a4, rows)
