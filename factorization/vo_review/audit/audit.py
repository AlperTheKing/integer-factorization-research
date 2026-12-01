"""Audit the supplied aggregate tables and labels without running a timed solver."""
import argparse
import csv
import ctypes
import hashlib
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median


def read_panel(path):
    rows, products = {}, set()
    for line in path.read_text().splitlines():
        if not line or not line[0].isdigit():
            continue
        bits, idx, n, p, q = map(int, line.split())
        assert (bits, idx) not in rows and n not in products, path
        assert n.bit_length() == bits and p != q and p * q == n and min(p, q) > 1
        rows[bits, idx] = (n, *sorted((p, q)))
        products.add(n)
    return rows


def prove_primes(primes, library):
    flint = ctypes.CDLL(str(library))
    ptr_type = ctypes.POINTER(ctypes.c_long)
    for name, types, ret in (
        ("fmpz_init", [ptr_type], None), ("fmpz_clear", [ptr_type], None),
        ("fmpz_set_str", [ptr_type, ctypes.c_char_p, ctypes.c_int], ctypes.c_int),
        ("fmpz_is_prime", [ptr_type], ctypes.c_int),
    ):
        fn = getattr(flint, name)
        fn.argtypes, fn.restype = types, ret
    value = ctypes.c_long()
    flint.fmpz_init(ctypes.byref(value))
    try:
        for p in sorted(primes):
            assert flint.fmpz_set_str(ctypes.byref(value), str(p).encode(), 10) == 0
            assert flint.fmpz_is_prime(ctypes.byref(value)) == 1, p
    finally:
        flint.fmpz_clear(ctypes.byref(value))


def parse_table(path):
    tables = {}
    for line in path.read_text().splitlines():
        if match := re.match(r"^(##+) Suite (A1|A2|B2|B):", line):
            table = tables.setdefault((match[2], "median" if match[1] == "##" else "mean"), {})
        elif line.startswith("| Bits |"):
            names = [part.strip() for part in line.strip(" |").split("|")]
        elif re.match(r"^\| \d", line):
            row = dict(zip(names, (part.strip() for part in line.strip(" |").split("|")), strict=True))
            costs = {}
            for key, value in row.items():
                if key in ("Bits", "N") or key.startswith("vs "):
                    continue
                match = re.fullmatch(r"([\d.]+) (us|ms)", value)
                assert match, (key, value)
                costs[key] = float(match[1]) * (1000 if match[2] == "ms" else 1)
            table[int(row["Bits"])] = (int(row["N"]), costs)
    assert len(tables) == 8
    return tables


def original_rows(paths, labels, aggregate):
    arms = ("vo_siqs-scalar", "msiqs")
    parsed = {arm: {} for arm in arms}
    for path in paths:
        with path.open() as fp:
            for row in csv.DictReader(fp, delimiter="\t"):
                method = row["method"]
                if method not in arms or row["bits"] != "200":
                    continue
                idx = int(row["idx"])
                assert int(row["rep"]) == 0 and idx not in parsed[method]
                assert int(row["ok"]) == 1 and int(row["wall_ns"]) > 0
                assert tuple(sorted((int(row["f1"]), int(row["f2"])))) == labels[200, idx][1:]
                parsed[method][idx] = int(row["wall_ns"]) / 1000
    for method in arms:
        assert set(parsed[method]) == set(range(10))
        vals = list(parsed[method].values())
        for name, stat in (("mean", mean), ("median", median)):
            stored = aggregate["B2", name][200][1][method]
            assert abs(stat(vals) - stored) <= 5.001, "Rows do not reproduce the published aggregate"
    pairs = [(parsed[arms[0]][i], parsed[arms[1]][i]) for i in range(10)]
    for i, (vo, ref) in enumerate(pairs):
        print(f"200-bit idx={i} VO={vo/1000:.3f} ms msiqs={ref/1000:.3f} ms")

    def metrics(sample):
        v, r = zip(*sample)
        return median(r) / median(v), median(y / x for x, y in sample), mean(r) / mean(v)

    rng = random.Random(198431)
    reps = list(zip(*(metrics(rng.choices(pairs, k=len(pairs))) for _ in range(50000))))
    print("VO wins", sum(v < r for v, r in pairs), "of", len(pairs))
    for label, point, samples in zip(("ratio of medians", "median paired ratio", "ratio of means"),
                                      metrics(pairs), reps):
        samples = sorted(samples)
        print(f"{label}: {point:.4f}, paired bootstrap 95% [{samples[1249]:.4f},{samples[48749]:.4f}]")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("neon", type=Path, help="VO source and benchmark directory")
    ap.add_argument("references", type=Path, help="baseline directory containing inputs.tsv")
    ap.add_argument("--flint", type=Path, help="64-bit FLINT shared library for exact primality checks")
    ap.add_argument("--original-rows", type=Path, nargs="+",
                    help="original driver TSVs for the 200-bit holdout, including printed factors")
    args = ap.parse_args()
    bench = args.neon / "bench"
    panel_paths = {k: bench / f for k, f in (
        ("dev128", "dev_inputs.tsv"), ("dev208", "dev208_inputs.tsv"),
        ("B", "holdout_inputs.tsv"), ("B2", "holdout208_inputs.tsv"))}
    panel_paths["reference"] = args.references / "inputs.tsv"
    panels = {k: read_panel(p) for k, p in panel_paths.items()}
    products, primes = {}, {}
    for k, rows in panels.items():
        products[k] = {n for n, _, _ in rows.values()}
        primes[k] = {v for _, p, q in rows.values() for v in (p, q)}
        print(k, len(rows), "products,", len(primes[k]), "distinct labeled primes;",
              "sha256", hashlib.sha256(panel_paths[k].read_bytes()).hexdigest())
    hold_p = products["B"] | products["B2"]
    hold_l = primes["B"] | primes["B2"]
    for k in ("dev128", "dev208", "reference"):
        print("holdout overlap with", k, "products", len(hold_p & products[k]),
              "prime labels", len(hold_l & primes[k]))
    assert len(hold_p) == 290
    if args.flint:
        prove_primes(hold_l, args.flint)
        print("FLINT exact prime checks:", len(hold_l), "passed")

    tables = parse_table(bench / "paired_results.md")
    print("Holdout timings and ranks; ratios use displayed values in microseconds")
    print("bits  n  best other (median)  ref/VOscalar  ref/VOnative  fastest median  fastest mean")
    for panel in ("B", "B2"):
        counts = Counter(bits for bits, _ in panels[panel])
        for bits, (n, med) in tables[panel, "median"].items():
            n_mean, means = tables[panel, "mean"][bits]
            assert n == n_mean == counts[bits]
            best = min((k for k in med if not k.startswith("vo_")), key=med.get)
            mean_winners = "/".join(k for k, v in means.items() if v == min(means.values()))
            print(bits, n, best, f"{med[best]/med['vo_siqs-scalar']:.4f}",
                  f"{med[best]/med['vo_siqs-native']:.4f}", min(med, key=med.get), mean_winners)
    if args.original_rows:
        original_rows(args.original_rows, panels["B2"], tables)
    else:
        print("Original input-level VO/msiqs times not supplied; paired uncertainty unavailable.")


if __name__ == "__main__":
    main()
