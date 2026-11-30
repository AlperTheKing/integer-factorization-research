"""Summarize measured request latencies using inputs as the independent units."""
from collections import Counter, defaultdict
from pathlib import Path
import random
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from wider_sign.study import read, save

METRICS = ("wall_ns", "factor_ns", "a4_ns", "cpu_ns")


def interval(pairs):
    groups = defaultdict(list)
    for stratum, left, right in pairs:
        groups[stratum].append((left, right))
    rng = random.Random(763199)
    ratios = []
    for _ in range(5000):
        lhs = rhs = 0
        for group in groups.values():
            for a, b in rng.choices(group, k=len(group)):
                lhs += a
                rhs += b
        ratios.append(lhs / rhs)
    ratios.sort()
    return ratios[124], ratios[4874]


def main():
    rows = read(HERE/"calls.tsv.gz")
    cases = defaultdict(list)
    strata = {}
    statuses = Counter()
    for row in rows:
        cases[(int(row["workers"]), row["arm"], row["n_hex"])].append(row)
        strata[row["n_hex"]] = (int(row["bits"]), row["seed"])
        statuses.update([row["p_status"], row["q_status"]])
    if (len(strata) != 80 or len(rows) != 3120 or
            any({r["repeat"] for r in data} != {"0","1","2"} or len(data) != 3 for data in cases.values())):
        raise ValueError("panel is incomplete")
    medians = {key: {metric: median(int(r[metric]) for r in data) for metric in METRICS}
               for key, data in cases.items()}
    summary, ratios = [], []
    for w in (1, 2):
        arms = sorted({arm for cap, arm, n in medians if cap == w})
        comparisons = [("quarter","reuse"), ("flat","shape"), ("quarter","shape"),
                       ("signed_tifa","quarter"), ("upstream","quarter")]
        if w == 1:
            comparisons.append(("flint","quarter"))
        for bits in (0, 144, 156, 168, 180, 192):
            inputs = sorted(n for n, (width, seed) in strata.items() if bits in (0,width))
            for arm in arms:
                values = [medians[w,arm,n] for n in inputs]
                row = dict(workers=w, bits=bits or "all", arm=arm, products=len(inputs))
                for metric in METRICS:
                    row[metric.replace("_ns","_ms")] = f"{mean(v[metric] for v in values)/1e6:.6f}"
                summary.append(row)
            for ref, cand in comparisons:
                pairs = [(strata[n], medians[w,ref,n]["wall_ns"],
                          medians[w,cand,n]["wall_ns"]) for n in inputs]
                ratio = sum(left for _,left,right in pairs) / sum(right for _,left,right in pairs)
                low, high = interval(pairs)
                ratios.append(dict(workers=w, bits=bits or "all", reference=ref, candidate=cand,
                                   ref_over_candidate=f"{ratio:.5f}", ci_low=f"{low:.5f}",
                                   ci_high=f"{high:.5f}"))
    save(HERE/"summary.tsv", list(summary[0]), summary)
    save(HERE/"ratios.tsv", list(ratios[0]), ratios)
    print(f"{len(rows)} measured calls, per-factor exact/probable A4 status counts {dict(statuses)}")
    for r in ratios:
        if r["bits"] == "all":
            print(*r.values())


if __name__ == "__main__":
    main()
