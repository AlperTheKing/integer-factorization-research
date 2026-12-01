"""Test the frozen deadline on independent measurements, charging all abandoned time."""
import csv
import gzip
import json
from pathlib import Path
import random
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from selection import ARMS, WIDTHS, read_times

TIFA, VO = ARMS.index("tifa"), ARMS.index("full_default")


def predicted(tifa, vo, limit):
    return tifa if tifa <= limit else limit + vo


def frozen_limit():
    _, cells = read_times()
    times = [(median(row[TIFA]), median(row[VO])) for row in cells]
    limits = {0, *(t for t, _ in times)}
    _, limit = min((sum(predicted(t, v, k) for t, v in times), k) for k in limits)
    if limit != 632541:
        raise ValueError(("training data differ from protocol", limit))
    return limit


def check_labels():
    labels = {}
    with (HERE / "inputs.tsv").open() as f:
        for row in csv.DictReader(f, delimiter="\t"):
            p, q, n = (int(row[k]) for k in ("p", "q", "n"))
            width = int(row["width"])
            if p*q != n or not p < q or (p.bit_length(), q.bit_length(), n.bit_length()) != (width, 130-width, 130):
                raise ValueError("invalid confirmation label")
            labels[row["panel"], row["width"], row["idx"]] = p, q
    slots = set()
    with gzip.open(HERE / "calls.tsv.gz", "rt") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            key = r["panel"], r["width"], r["idx"]
            slot = key + (r["arm"], r["rep"])
            if (slot in slots or (int(r["p"]), int(r["q"])) != labels[key] or
                r["ok"] != "1" or any(r[k] not in ("1","2") for k in ("a4_p","a4_q"))):
                raise ValueError(("incorrect call", slot))
            slots.add(slot)
    expected = {(s, str(w), str(i), a, str(rep)) for s in ("a", "b") for w in WIDTHS for i in range(5)
                for a in (*ARMS, "sieve_scalar", "sieve_default") for rep in range(3)}
    if slots != expected:
        raise ValueError("incomplete confirmation")


def main():
    check_labels()
    limit = frozen_limit()
    keys, cells = read_times(HERE / "calls.tsv.gz")
    totals = [[sum(r) for r in row] for row in cells]
    projected = [sum(predicted(t,v,limit) for t,v in zip(row[TIFA],row[VO])) for row in cells]
    finishes = [sum(t <= limit for t in row[TIFA]) for row in cells]
    groups = [[i for i,k in enumerate(keys) if k[:2] == (tag,w)] for tag in ("a","b") for w in WIDTHS]

    def summary(indices):
        sums = list(map(sum,zip(*(totals[i] for i in indices))))
        replay = sum(projected[i] for i in indices)
        calls = 3*len(indices)
        complete = sum(finishes[i] for i in indices)
        margin = min(sums) - replay
        return {"calls": calls, "completed_within_limit": complete,
                "mean_full_ms": {arm: round(t/calls/1e6, 6) for arm,t in zip(ARMS,sums)},
                "mean_projected_ms": round(replay/calls/1e6, 6),
                "best_fixed_over_projected": min(sums)/replay,
                "overhead_budget_ns_per_input": margin/calls,
                "overhead_budget_ns_per_timeout": margin/(calls-complete) if complete < calls else None}
    rng = random.Random(401753)
    samples = []
    for _ in range(10_000):
        idx = [i for g in groups for i in rng.choices(g,k=len(g))]
        samples.append(summary(idx)["best_fixed_over_projected"])
    samples.sort()
    result = {"deadline_ns": limit, "all": summary(list(range(len(keys)))),
              "paired_interval_95": [samples[249],samples[9749]],
              "panel": {tag: summary([i for i,k in enumerate(keys) if k[0] == tag]) for tag in ("a","b")},
              "width": {str(w): summary([i for i,k in enumerate(keys) if k[1] == w]) for w in WIDTHS}}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
