"""Validate the public rank ledger and summarize paired elimination times."""
import csv
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path


def read(path):
    with Path(path).open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main(times, ledger):
    expected = {r["n_hex"]: (int(r["nullity"]), int(r["first"] if "first" in r else r["first_position"]))
                for r in read(ledger) if r["policy"] in ("global", "global_131071")}
    data = defaultdict(dict)
    canonical = {}
    for r in read(times):
        n = r["n_hex"]
        assert expected[n] == (int(r["nullity"]), int(r["first"]))
        k = int(r["bits"]), n, r["method"]
        counts = tuple(int(r[s]) for s in "rows live0 live1 shared private0 private1 emit0 emit1".split())
        assert canonical.setdefault(k, counts) == counts
        rotation = int(r["round"])
        assert rotation not in data[k]
        data[k][rotation] = int(r["wall_ns"])
    reps = set(range(1, 1+max(max(v) for v in data.values())))
    assert all(set(t) == reps for t in data.values())
    assert {k[1] for k in data} == set(expected)
    print("bits\tmethod\treference\tcases\tmean_us\treference_over_method\tpaired_lo95\tpaired_hi95\trows\tretained\temits\tmissing_first")
    for width in sorted({k[0] for k in data}):
        cases = sorted({k[1] for k in data if k[0] == width})
        for method, refs in [("global", ["global"]), ("local1", ["global"]),
                             ("local2", ["global","local1"]), ("global_peel", ["global"]),
                             ("local1_peel", ["global_peel"]),
                             ("local2_peel", ["global_peel","local1_peel"])]:
            for ref in refs:
                paired = [(statistics.median(data[width,n,ref].values()),
                           statistics.median(data[width,n,method].values())) for n in cases]
                def ratio(x):
                    return sum(a for a,_ in x) / sum(b for _,b in x)
                rng = random.Random(3829)
                b = sorted(ratio(rng.choices(paired,k=len(paired))) for _ in range(9999))
                census = [canonical[width,n,method] for n in cases]
                counts = [sum(c[0] for c in census), sum(c[1]+c[2] for c in census),
                          sum(c[6]+c[7] for c in census), sum(expected[n][1]==0 for n in cases)]
                print(width, method, ref, len(cases),
                      f"{statistics.mean(v for _,v in paired)/1000:.3f}", f"{ratio(paired):.4f}",
                      f"{b[249]:.4f}", f"{b[9749]:.4f}", *counts, sep="\t")


if __name__ == "__main__":
    main(*sys.argv[1:])
