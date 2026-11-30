"""Independent, matched 2×2 comparison of complete factorization services."""
from collections import Counter
import json
import math
import os
import random
import sys
from unittest.mock import patch

from cross_inputs import HERE, STAGES, digest, draw, freeze, read_rows, save_rows
import compare

BINARY = compare.STOCK.parent / "early_cross/driver"
FACTORS = {f"{pre}_{end}": (BINARY, {"EARLY_FACTOR_MODE": pre, "EARLY_TERMINAL": end})
           for pre in ("stock", "ecm") for end in ("paired", "q9")}
ARMS = {"tifa": (compare.STOCK, {}), "yama": (compare.STOCK.parent / "early_yama/driver", {}), **FACTORS}
DEFAULT = {"SIQS_MAIN_WORKERS": "1", "SIQS_MAIN_Q9": "0", "OMP_NUM_THREADS": "1",
           "EARLY_FACTOR_MODE": "stock", "EARLY_TERMINAL": "paired"}
LIMIT = 12_000_000_000
PIN = HERE / "cross_pins.json"


def cases():
    records = read_rows(HERE / "cross_inputs.tsv.gz")
    out = {}
    for verified, row in zip(draw(), records, strict=True):
        assert all(str(v) == row[k] for k, v in verified.items())
        f = [v.split("^") for v in row["factors"].split(",")]
        n = int(row["n_hex"], 16)
        assert math.prod(int(p, 16) ** int(e) for p, e in f) == n
        assert int(row["max_exponent"]) == math.gcd(*(int(e) for p, e in f))
        out[row["id"]] = row
    assert len(out) == 96
    return out


def order(group, rot):
    ids = sorted(group)
    random.Random(f"factorial-input/v1/{rot}").shuffle(ids)
    for i in ids:
        methods = list(ARMS)
        random.Random(f"factorial-arms/v1/{rot // 2}/{i}").shuffle(methods)
        for a in methods[::(-1 if rot % 2 else 1)]:
            yield i, a


def path(rot):
    return HERE / f"cross_service_{rot}.tsv.gz"


def design():
    files = {HERE / p for p in ("cross_protocol.md", "cross_study.py", "cross_analysis.py", "cross_inputs.py",
                                "cross_label.py", "cover_holdout_label.py", "cross_population.json", "cross_inputs.tsv.gz", "cross_build.json", "cross_check.json",
                                "yama_build.json", "yama_check.json")}
    files.update((STAGES / "compare.py", STAGES / "compare_results.py", compare.A4, compare.RUST, compare.RESIDUAL))
    for p, env in ARMS.values():
        files.add(p)
        if p != compare.STOCK:
            files.update(p.parent.glob("*.dylib"))
    return dict(arms={a: [str(p), DEFAULT | env] for a, (p, env) in ARMS.items()}, deadline_ns=LIMIT,
                hashes={str(p): digest(p) for p in sorted(files)})


def run():
    assert json.loads(PIN.read_text()) == design()
    group = cases()
    compare.ARMS = {a: p for a, (p, _) in ARMS.items()}
    compare.LIMIT = LIMIT
    for rot in range(4):
        plan = list(order(group, rot))
        dst = path(rot)
        if dst.exists():
            assert [(r["id"], r["arm"]) for r in read_rows(dst)] == plan
            continue
        rows = []
        for slot, (ident, a) in enumerate(plan):
            with patch.dict(os.environ, DEFAULT | ARMS[a][1]):
                rows.append(compare.request(group[ident], a, rot, slot))
        save_rows(dst, rows)
        print(rot, Counter(r["status"] for r in rows), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "freeze":
        cases()
        freeze(PIN, design())
    elif sys.argv[1] == "run":
        run()
    else:
        raise ValueError("use freeze or run")
