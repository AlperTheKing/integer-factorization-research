"""Time complete outputs and one-divisor outputs independently on the matched panel."""
import argparse
from collections import defaultdict
import csv
import ctypes
import gzip
import importlib.util
from itertools import combinations
import json
from math import prod
from pathlib import Path
import random
from statistics import mean, median

from build import A4, ARMS, HERE, INPUTS, MANIFEST, PREVIOUS, digest

spec = importlib.util.spec_from_file_location("previous_fixture_api", PREVIOUS / "bench.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)
SPLITS = {"first_vo": "vo_default", "first_tifa": "tifa"}
ORDER = (*ARMS, *SPLITS)
SHAPES = (1, 2, 4)
REPS = 4
SEED = 0x1F4C60


def load_cases():
    with INPUTS.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    cases = []
    for r in rows:
        labels = [int(r[f"p{i}"]) for i in range(4) if r[f"p{i}"]]
        n = int(r["n"])
        if labels != sorted(set(labels)) or prod(labels) != n or n.bit_length() != 130:
            raise ValueError(("label error", r))
        # The product list is used only after both measurement clocks stop.
        proper = {prod(v) for k in range(1, len(labels)) for v in combinations(labels, k)}
        cases.append((int(r["idx"]), int(r["block"]), int(r["shape"]), n, labels, proper))
    return cases


def measure(apis, arm, case, a4):
    idx, _, _, n, labels, proper = case
    partial = arm in SPLITS
    # The previous adapter measures both end points, including identical work
    # to expose one divisor, reconstruct its complement, and check their product.
    values, verdicts, divisor, ok, extract_ns, service_ns = api.measure(
        apis[SPLITS.get(arm, arm)], "first_vo" if partial else arm, idx, n, a4)
    if partial:
        ok = ok and len(values) == 2 and divisor in proper and all(v in proper for v in values)
    else:
        ok = ok and values == labels and len(verdicts) == len(labels) and all(v in (1, 2) for v in verdicts)
    return dict(values=",".join(map(str, values)), a4=",".join(map(str, verdicts)),
                divisor=divisor or "", ok=int(ok), extract_ns=extract_ns, service_ns=service_ns)


def summarize(raw):
    cells = defaultdict(list)
    for row in raw:
        cells[(row["shape"], row["arm"], row["block"])].append(row)
    with (HERE / "summary.tsv").open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("shape", "arm", "endpoint", "blocks", "repetitions", "failed_calls",
                    "mean_input_median_extract_ms", "mean_input_median_service_ms"))
        for shape in SHAPES:
            for arm in ORDER:
                groups = [cells[(shape, arm, b)] for b in range(20)]
                if any(len(group) != REPS for group in groups):
                    raise ValueError(("missing rows", shape, arm))
                failures = sum(1 - r["ok"] for g in groups for r in g)
                clocks = []
                if not failures:
                    for key in ("extract_ns", "service_ns"):
                        clocks.append(f"{mean(median(r[key] for r in group) for group in groups)/1e6:.6f}")
                w.writerow((shape, arm, "split" if arm in SPLITS else "complete",
                            20, REPS, failures, *(clocks or ["", ""])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--a4", type=Path, required=True)
    args = parser.parse_args()
    hashes = json.loads((HERE / "build.json").read_text())["sha256"]
    if digest(INPUTS) != MANIFEST or digest(args.a4) != A4:
        raise ValueError("manifest or A4 differs")
    cases = load_cases()
    a4 = api.bind(ctypes.CDLL(str(args.a4.resolve())), "a4pair_verdict",
                  [ctypes.c_uint64, ctypes.c_uint64], ctypes.c_int)
    apis = {}
    raw = []
    try:
        for arm in ARMS:
            lib = args.build / (arm + ".dylib")
            if digest(lib) != hashes[lib.name]:
                raise ValueError(("library differs", arm))
            apis[arm] = api.Api(lib)
        for shape in SHAPES:
            case = next(row for row in cases if row[2] == shape)
            for arm in ORDER:
                if not measure(apis, arm, case, a4)["ok"]:
                    raise ValueError(("warm-up failed", case[0], arm))
        for rep in range(REPS):
            order = cases.copy()
            random.Random(SEED + rep).shuffle(order)
            for case in order:
                idx, block, shape = case[:3]
                for position in range(len(ORDER)):
                    arm = ORDER[(idx + rep + position) % len(ORDER)]
                    result = measure(apis, arm, case, a4)
                    raw.append(dict(idx=idx, block=block, shape=shape, rep=rep, position=position,
                                    arm=arm, **result))
        import io
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=raw[0].keys(), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(raw)
        (HERE / "calls.tsv.gz").write_bytes(gzip.compress(stream.getvalue().encode(), mtime=0))
        summarize(raw)
        if any(not r["ok"] for r in raw):
            raise ValueError("some outputs failed; raw rows preserved")
    finally:
        for obj in apis.values():
            obj.close()


if __name__ == "__main__":
    main()
