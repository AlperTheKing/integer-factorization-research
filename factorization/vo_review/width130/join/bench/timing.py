"""Interleave one-worker complete services on a development or frozen holdout split."""
import argparse
from collections import defaultdict
import csv
import ctypes
import gzip
import importlib.util
import io
import json
from pathlib import Path
import random
from statistics import mean, median

from build import HERE, MANIFEST, SHARED, STOCK, WIDTHS, digest, fixtures

spec = importlib.util.spec_from_file_location("common_fixture_api", SHARED / "bench.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)
JOINS = ("join0", "join2", "join4", "join7", "join11")
ARMS = (*STOCK, *JOINS)
REPS = 4
SEED = 0xAC3B137


def load_a4(path):
    hashes = json.loads((HERE / "build.json").read_text())["sha256"]
    if digest(path) != hashes["liba4pair.dylib"]:
        raise ValueError("A4 binary changed")
    return api.bind(ctypes.CDLL(str(path.resolve())), "a4pair_verdict",
                    [ctypes.c_uint64, ctypes.c_uint64], ctypes.c_int)


def load_arm(arm, stock_dir, native_dir):
    stock = arm in STOCK
    if not stock and arm not in JOINS:
        raise ValueError(("unknown arm", arm))
    folder = HERE if stock else HERE.parent / "native"
    receipt = json.loads((folder / "build.json").read_text())
    sources = receipt["sha256"] if stock else receipt["sources"]
    hashes = receipt["sha256"] if stock else receipt["dylibs"]
    lib = (stock_dir if stock else native_dir) / (arm + ".dylib")
    if sources["inputs.tsv"] != MANIFEST or digest(lib) != hashes[lib.name]:
        raise ValueError(("changed native build", lib))
    return api.Api(lib)


def measured(service, arm, row, a4):
    idx, n, p, q = (int(row[key]) for key in ("idx", "n", "p", "q"))
    values, verdicts, _, ok, extract, full = api.measure(service, arm, idx, n, a4)
    ok = ok and values == [p, q] and len(verdicts) == 2 and all(v in (1, 2) for v in verdicts)
    return dict(values=",".join(map(str, values)), a4=",".join(map(str, verdicts)), ok=int(ok),
                extract_ns=extract, service_ns=full)


def write_table(path, rows, compress=False):
    buf = io.StringIO(newline="")
    out = csv.DictWriter(buf, rows[0].keys(), delimiter="\t", lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    contents = buf.getvalue().encode()
    pending = path.with_suffix(path.suffix + ".tmp")
    pending.write_bytes(gzip.compress(contents, mtime=0) if compress else contents)
    pending.replace(path)


def summary(split, raw):
    cells = defaultdict(list)
    for row in raw:
        cells[row["arm"], int(row["width"]), row["idx"]].append(row)
    stats = []
    for arm in ARMS:
        for width in (*WIDTHS, "all"):
            groups = [g for (a, w, _), g in cells.items() if a == arm and (w == width or width == "all")]
            size = (10 if split == "train" else 20) * (len(WIDTHS) if width == "all" else 1)
            if len(groups) != size or any(len(g) != REPS for g in groups):
                raise ValueError(("incomplete observations", width, arm))
            failed = sum(1 - r["ok"] for g in groups for r in g)
            def milliseconds(key):
                return "" if failed else f"{mean(median(r[key] for r in g) for g in groups)/1e6:.9f}"
            stats.append(dict(arm=arm, width=width, inputs=size, repetitions=REPS, failed=failed,
                              mean_extract_ms=milliseconds("extract_ns"), mean_service_ms=milliseconds("service_ns")))
    return stats


def check_selection():
    lock = json.loads((HERE.parent / "selection.json").read_text())
    if (lock["train_raw_sha256"] != digest(HERE / "train.tsv.gz") or
        lock["train_summary_sha256"] != digest(HERE / "summary-train.tsv") or
        lock["primary"] not in JOINS or lock["robust"] not in JOINS):
        raise ValueError("training-based selection receipt does not match")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["train", "holdout"])
    for opt in ("stock", "native", "a4"):
        parser.add_argument("--" + opt, type=Path, required=True)
    args = parser.parse_args()
    if args.split == "holdout":
        check_selection()
    panel = fixtures()
    cases = [row for row in panel if row["split"] == args.split]
    services = {}
    raw = []
    a4 = load_a4(args.a4)
    try:
        for arm in ARMS:
            services[arm] = load_arm(arm, args.stock, args.native)
            if not measured(services[arm], arm, panel[0], a4)["ok"]:
                raise ValueError(("bad warm-up", arm))
        for rep in range(REPS):
            inputs = cases.copy()
            random.Random(SEED + rep).shuffle(inputs)
            for row in inputs:
                index = int(row["idx"])
                # Each method occupies complementary positions on the same input
                # in each pair of repetitions, reducing linear order bias.
                order = list(ARMS)
                random.Random(SEED + (rep//2)*1009 + index).shuffle(order)
                if rep % 2:
                    order.reverse()
                for position, arm in enumerate(order):
                    result = measured(services[arm], arm, row, a4)
                    raw.append(dict(idx=index, split=args.split, width=int(row["width"]),
                                    rep=rep, position=position, arm=arm, **result))
    finally:
        for svc in services.values():
            svc.close()
    write_table(HERE / (args.split + ".tsv.gz"), raw, compress=True)
    write_table(HERE / ("summary-" + args.split + ".tsv"), summary(args.split, raw))
    if not all(r["ok"] for r in raw):
        raise ValueError("unverified outputs present in raw results")


if __name__ == "__main__":
    main()
