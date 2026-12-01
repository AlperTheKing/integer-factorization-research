"""Check the five actual prefix lengths against the eleven-curve control off clock."""
import argparse
import csv
import ctypes as ct
import json
from math import prod
from pathlib import Path
import sys

from build import digest, HERE, INPUT, LEVELS

List4 = (ct.c_uint64 * 4) * 4
NAMES = ("early", "pm1", "ecm", "vo", "stock_siqs_after_vo_miss")


def load(path, observed):
    api = ct.CDLL(str(path))
    api.fixture_init.argtypes = []
    api.fixture_init.restype = ct.c_int
    api.fixture_close.argtypes = []
    api.fixture_close.restype = None
    api.fixture_call.argtypes = [ct.c_uint, ct.c_int, ct.POINTER(ct.c_uint64 * 4)]
    api.fixture_call.restype = ct.c_int
    if observed:
        api.fixture_diagnostic.argtypes = [ct.POINTER(ct.c_uint)]
        api.fixture_diagnostic.restype = ct.c_int
    if not api.fixture_init():
        raise ValueError(f"failed to initialize {path}")
    return api


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--split", choices=("train", "holdout"), required=True)
    a = p.parse_args()
    receipt = json.loads((HERE/"build.json").read_text())
    if digest(INPUT) != receipt["sources"]["inputs.tsv"]:
        raise ValueError("inputs differ")
    with INPUT.open() as f:
        rows = [r for r in csv.DictReader(f, delimiter="\t")
                if r["split"] == a.split or (r["split"] == "warm" and a.split == "train")]
    results = []
    for cap in LEVELS:
        apis = []
        try:
            for observed in (False, True):
                suffix = "-observed" if observed else ""
                path = a.out / f"join{cap}{suffix}.dylib"
                if digest(path) != receipt["dylibs"][path.name]:
                    raise ValueError(f"lib mismatch {path}")
                apis.append(load(path, observed))
            if any(api.fixture_call(181, 0, List4()) != 0 for api in apis):
                raise ValueError("invalid index accepted")
            for r in rows:
                idx = int(r["idx"])
                labels = sorted([int(r["p"]), int(r["q"])])
                if prod(labels) != int(r["n"]):
                    raise ValueError(f"invalid labels on {idx}")
                for api in apis:
                    out = List4()
                    count = api.fixture_call(idx, 0, out)
                    actual = sorted(sum(word << (64*i) for i, word in enumerate(v)) for v in out[:count])
                    if count != 2 or actual != labels:
                        raise ValueError((cap, idx, actual, labels))
                curves = ct.c_uint()
                code = apis[1].fixture_diagnostic(ct.byref(curves))
                if code not in range(len(NAMES)):
                    raise ValueError(("unknown path", cap, idx, code))
                method = NAMES[code]
                if curves.value > cap or (code in (3,4) and curves.value != cap):
                    raise ValueError(("prefix mismatch", cap, idx, curves.value, method))
                results.append((idx, r["split"], r["width"], cap, curves.value, method))
        finally:
            for api in apis:
                api.fixture_close()
    full = {idx: (c, m) for idx, _, _, cap, c, m in results if cap == 11}
    for idx, _, _, cap, curves, method in results:
        fc, fm = full[idx]
        if fm in ("early", "pm1") or (fm == "ecm" and fc <= cap):
            if (curves, method) != (fc, fm):
                raise ValueError(("shared prefix disagrees", idx, cap, curves, method, fc, fm))
        elif method not in ("vo", "stock_siqs_after_vo_miss"):
            raise ValueError(("wrong fallback", idx, cap, curves, method))
    w = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    w.writerow(("idx", "split", "width", "cap", "curves_attempted", "root_method"))
    w.writerows(sorted(results))


if __name__ == "__main__":
    main()
