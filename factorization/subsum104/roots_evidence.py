"""Compare actual common-budget collection and unrestricted congruences on identical inputs."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from profile import timing


def read(path):
    with open(path) as src:
        yield from csv.DictReader((line for line in src if not line.startswith("#")), delimiter="\t")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("timings","probe","expanded","unions"):
        ap.add_argument(arg,type=Path)
    args = ap.parse_args()
    times = {v[0]:v[3]/1000 for k,v in timing(args.timings).items() if k[1] == "two-prime"}
    hits = defaultdict(set)
    counted = set()
    for r in read(args.probe):
        n,m,d = int(r["n_hex"],16),int(r["branch"]),int(r["divisor_hex"],16)
        if n not in times or not 0 <= m < 6 or (n,m) in counted or d and (not 1 < d < n or n % d):
            raise ValueError("invalid or duplicate production outcome")
        counted.add((n,m))
        if d:
            hits[m].add(n)
    if len(times) != 96 or len(counted) != 6*len(times):
        raise ValueError("incomplete production probe")
    ideal = defaultdict(set)
    audited = set()
    for r in [*read(args.expanded), *read(args.unions)]:
        n,d = int(r["n_hex"],16),int(r["divisor_hex"],16)
        if n not in times or d and (not 1 < d < n or n % d):
            raise ValueError("invalid oracle split")
        if "mode" in r:
            m = int(r["mode"])-1
        elif r["union"] == "original8+centered8+complete1":
            m = 5
        else:
            continue
        if (m not in (3,4,5) or (n,m) in audited or
            int(r["p_hex"],16)*int(r["q_hex"],16) != n or
            bool(d) != bool(int(r["productive_basis_vectors"]) or int(r["direct_nonunits"]))):
            raise ValueError("inconsistent oracle witness")
        audited.add((n,m))
        if d:
            ideal[m].add(n)
    if len(audited) != 3*len(times):
        raise ValueError("missing candidate envelope")
    print("# All times use measured per-input direct-KMPQS medians in the matched 12-way run.")
    print("# A free complete solution on every mathematically productive source set, unchanged direct timing on misses.")
    print("policy\tbits\tinputs\tactual_splits\tpossible_splits\tdirect_us\tfree_hit_model_us\tdirect/model")
    for m,name in [(3,"all-CRT-48"),(4,"all-CRT-81"),(5,"pooled-relations")]:
        if hits[m] - ideal[m]:
            raise ValueError("native split lacks unrestricted certificate")
        for lo,hi in [(72,80),(81,88),(89,96),(97,104),(72,104)]:
            ids = {n for n in times if lo <= n.bit_length() <= hi}
            base, left = sum(times[n] for n in ids), sum(times[n] for n in ids-ideal[m])
            print(name,f"{lo}-{hi}",len(ids),len(ids & hits[m]),len(ids & ideal[m]),
                  f"{base/len(ids):.3f}",f"{left/len(ids):.3f}",
                  f"{base/left:.3f}" if left else "unbounded",sep="\t")
    print("# Actual splits by branch ID (16,48,80 existing strips; 48,81 all roots; pooled).")
    print("#", *(len(hits[m]) for m in range(6)))


if __name__ == "__main__":
    main()
