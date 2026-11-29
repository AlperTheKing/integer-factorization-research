"""Audit public decisions and optionally time complete, checked factorizations."""

import argparse
from collections import Counter, defaultdict
import csv
import ctypes
import hashlib
import importlib.util
import pathlib
import statistics as st
import time
from build import PUBLIC


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def inputs():
    rows = []
    with PUBLIC.open() as fp:
        for r in csv.DictReader(fp, delimiter="\t"):
            rows.append((int(r["seed"]), int(r["id"]), int(r["bits"]), int(r["n_hex"], 16),
                         tuple(sorted((int(r["p_hex"], 16), int(r["q_hex"], 16))))))
    return rows


class Stream:
    def __init__(self):
        self.digests = defaultdict(hashlib.sha256)
        self.counts = Counter()

    def __call__(self, key, *args):
        self.counts[key] += 1
        body = args[0] if key == "sieve" else repr(args).encode()
        h = self.digests[key]
        h.update(len(body).to_bytes(8, "little"))
        h.update(body)


def audit(out, writer):
    plain = load(out / "audit_plain.py", "plain_audit")
    hybrid = load(out / "audit_native.py", "hybrid_audit")
    plain_prod = load(out / "upstream.py", "plain")
    hybrid_prod = load(out / "candidate.py", "hybrid")
    writer.writerow(["seed", "id", "bits", "factor", "event", "count", "sha256"])
    for seed, index, bits, n, expected in inputs():
        traced = seed == 105311 and index < 33
        if traced:
            plain._probe = Stream()
            hybrid._probe = Stream()
            factor = plain.split(n)
            assert factor == hybrid.split(n)
            assert plain._probe.counts == hybrid._probe.counts
            for key in sorted(plain._probe.counts):
                digest = plain._probe.digests[key].hexdigest()
                assert digest == hybrid._probe.digests[key].hexdigest(), (n, key)
                writer.writerow([seed, index, bits, factor, key, plain._probe.counts[key], digest])
        factor = plain_prod.split(n)
        assert factor == hybrid_prod.split(n) and factor in expected and n == expected[0]*expected[1]
        writer.writerow([seed, index, bits, factor, "decision", 1, ""])


class Reference:
    def __init__(self, lib):
        u64, ptr = ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64)
        self.api = ctypes.CDLL(str(lib))
        self.api.comparison_create.argtypes = []
        self.api.comparison_create.restype = ctypes.c_void_p
        self.api.comparison_classical.argtypes = [ctypes.c_void_p, u64, u64, ptr]
        self.api.comparison_verify.argtypes = [u64, u64, u64, ptr]
        self.api.comparison_free.argtypes = [ctypes.c_void_p]
        self.ctx = self.api.comparison_create()
        if not self.ctx:
            raise MemoryError("classical context")

    def run(self, n, splitter=None):
        hi, lo = n >> 64, n & ((1 << 64) - 1)
        pair = (ctypes.c_uint64 * 2)()
        if splitter:
            d = splitter(n)
            if d and self.api.comparison_verify(hi, lo, d, pair):
                return (pair[0], pair[1]), "candidate"
        status = self.api.comparison_classical(self.ctx, hi, lo, pair)
        assert status in (1, 2)
        return (pair[0], pair[1]), ["", "classical", "flint"][status]

    def close(self):
        self.api.comparison_free(self.ctx)


def benchmark(out, lib, writer):
    ref = Reference(lib)
    mods = {"plain": load(out / "upstream.py", "plain").split,
            "hybrid": load(out / "candidate.py", "hybrid").split, "classical": None}
    data = inputs()
    for seed, index, _, n, expected in data:
        if seed == 105311 and index in (5, 17, 29):
            for fn in mods.values():
                assert ref.run(n, fn)[0] == expected
    writer.writerow(["seed", "id", "bits", "repeat", "order", "method", "path", "ns"])
    for seed, index, bits, n, expected in data:
        if seed != 105323 or index >= 33:
            continue
        for rep in range(3):
            methods = list(mods)
            shift = (index + rep) % len(methods)
            for order, name in enumerate(methods[shift:] + methods[:shift]):
                start = time.perf_counter_ns()
                pair, path = ref.run(n, mods[name])
                elapsed = time.perf_counter_ns() - start
                assert pair == expected
                writer.writerow([seed, index, bits, rep, order, name, path, elapsed])
    ref.close()


def summarize(path):
    values = defaultdict(lambda: defaultdict(list))
    routes = Counter()
    with path.open() as fp:
        for row in csv.DictReader(fp, delimiter="\t"):
            values[int(row["bits"])][row["method"]].append(int(row["ns"]))
            routes[row["method"], row["path"]] += 1
    methods = ["plain", "hybrid", "classical"]
    med = {k: {m: st.median(v[m]) for m in methods} for k, v in values.items()}
    for low, high in [(72, 104), (72, 82), (83, 93), (94, 104)]:
        panel = [v for k, v in med.items() if low <= k <= high]
        print(low, high, "us",
              *(round(st.median(v[m] for v in panel)/1000, 1) for m in methods))
        for a, b in [("plain", "hybrid"), ("hybrid", "classical")]:
            print(a, "/", b, "paired", round(st.median(v[a]/v[b] for v in panel), 3),
                  "sum", round(sum(v[a] for v in panel)/sum(v[b] for v in panel), 3))
    print("paths:", dict(routes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=pathlib.Path)
    parser.add_argument("mode", choices=("audit", "time", "summarize"))
    parser.add_argument("tsv", type=pathlib.Path)
    parser.add_argument("--reference", type=pathlib.Path)
    args = parser.parse_args()
    if args.mode == "summarize":
        summarize(args.tsv)
    else:
        with args.tsv.open("x", newline="") as f:
            writer = csv.writer(f, delimiter="\t", lineterminator="\n")
            if args.mode == "audit":
                audit(args.out, writer)
            else:
                benchmark(args.out, args.reference, writer)
