"""Paired by input, treating repetitions as repeated observations of the same product."""
import csv
import gzip
import random
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("base", "chunk", "direct", "msiqs")


def ratio_interval(base, arm, seed):
    rng = random.Random(seed)
    n = len(base)
    samples = []
    for _ in range(10000):
        idx = rng.choices(range(n), k=n)
        samples.append(sum(base[i] for i in idx)/sum(arm[i] for i in idx))
    samples.sort()
    return samples[249], samples[9749]


def main():
    cells, seen, label, work = defaultdict(list), set(), {}, {}
    with gzip.open(HERE/"calls.tsv.gz","rt") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            panel, bits, idx = r["panel"], int(r["bits"]), int(r["idx"])
            a, rep, slot = r["arm"],int(r["rep"]),int(r["slot"])
            key = panel,bits,idx
            n,p,q = (int(r[k]) for k in ("n","p","q"))
            assert p*q == n and n.bit_length() == bits and p < q
            assert label.setdefault(key,(n,p,q)) == (n,p,q)
            assert r["a4_p"] in ("1","2") and r["a4_q"] in ("1","2")
            assert (key,a,rep) not in seen and 0 <= rep < 4 and 0 <= slot < 4
            seen.add((key,a,rep))
            if a != "msiqs":
                counts = tuple(int(r[k]) for k in ("polys","cands","full_rels","lp1_rels","deps_tested"))
                assert work.setdefault(key,counts) == counts
            ext,full = (int(r[k]) / 1e6 for k in ("extraction_ns","complete_ns"))
            assert 0 < ext <= full
            cells[key,a].append((ext,full,slot))
    assert len(seen) == 46*4*4 and len(label)==46
    for key in label:
        for arm in ARMS:
            assert {u[2] for u in cells[key,arm]} == set(range(4))
    w = csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    w.writerow("panel bits inputs arm mean_extraction_ms mean_complete_ms median_complete_ms base_over_arm ci025 ci975 wins_over_base".split())
    for panel in ("first","second","fresh","neon"):
        group = [key for key in sorted(label) if (key[0] in ("first","second") if panel=="fresh" else key[0]==panel)]
        for bits in sorted({key[1] for key in group}):
            keys=[key for key in group if key[1]==bits]
            base=[st.median(row[1] for row in cells[key,"base"]) for key in keys]
            for arm in ARMS:
                ext=[st.median(row[0] for row in cells[key,arm]) for key in keys]
                times=[st.median(row[1] for row in cells[key,arm]) for key in keys]
                low,high=ratio_interval(base,times,648000+bits)
                values=(st.mean(ext),st.mean(times),st.median(times),sum(base)/sum(times),low,high)
                w.writerow([panel,bits,len(keys),arm,*(f"{v:.5f}" for v in values),
                            sum(x<y for x,y in zip(times,base))])


if __name__ == "__main__":
    main()
