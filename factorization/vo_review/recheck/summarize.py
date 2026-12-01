import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path
import random
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
KINDS = ("full", "1lp", "2lp")


def read(p):
    with (gzip.open(p, "rt") if p.suffix == ".gz" else p.open()) as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def paired_interval(pairs, seed):
    rng = random.Random(seed)
    samples = []
    for _ in range(4000):
        xs = rng.choices(pairs, k=len(pairs))
        a = sum(x for x, _ in xs)
        b = sum(y for _, y in xs)
        samples.append(b / a)
    samples.sort()
    return samples[100], samples[3899]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", type=Path, default=HERE / "inputs.tsv")
    parser.add_argument("--results-dir", type=Path, default=HERE)
    args = parser.parse_args()
    rows = read(args.inputs)
    labels = {r["n"]: (r["p"], r["q"]) for r in rows}
    assert len(rows) == len(labels) == 178
    reg = defaultdict(dict)
    for c in read(args.results_dir / "calls.tsv.gz"):
        n, arm, rep = c["n"], c["arm"], int(c["rep"])
        assert rep not in reg[n, arm] and c["bits"] == str(int(n).bit_length())
        assert labels[n] == (c["p"], c["q"]) and int(c["p"])*int(c["q"]) == int(n)
        assert int(c["a4p"]) in (1,2) and int(c["a4q"]) in (1,2)
        reg[n, arm][rep] = c
    tr = {(r["n"], r["arm"]): r for r in read(args.results_dir / "trace.tsv")}
    assert len(tr) == len(reg) == 356
    for (n, arm), group in reg.items():
        assert set(group) == set(range(8))
        assert sorted(int(v["slot"]) for v in group.values()) == [0]*4 + [1]*4
        assert int(tr[n,arm]["attempts"]) == 1 and labels[n] == (tr[n,arm]["p"], tr[n,arm]["q"])
        for rep, c in group.items():
            assert int(c["slot"]) != int(reg[n,"open" if arm=="base" else "base"][rep]["slot"])
    writer=csv.writer(sys.stdout, delimiter="\t",lineterminator="\n")
    writer.writerow(["panel","bits","inputs","open_affected","open_would_reject","saved_full","saved_1lp","saved_2lp",
                     "base_stored","open_stored","base_polys","open_polys","base_complete_us","open_complete_us",
                     "time_ratio","paired_lower95","paired_upper95"])
    for panel in ("reference","holdout","fresh","all"):
        for bits in (60,100,128):
            inputs=[r["n"] for r in rows if int(r["bits"])==bits and (r["panel"]==panel or panel=="all")]
            if not inputs: continue
            pairs=[tuple(median(int(v["complete_ns"]) for v in reg[n,arm].values()) for arm in ("base","open")) for n in inputs]
            av=[mean(v[i] for v in pairs) for i in (0,1)]
            def total(arm,key):
                return sum(int(tr[n,arm][key]) for n in inputs)
            saved=[sum(total("open",p+"_saved_"+k) for p in ("narrow","wide")) for k in KINDS]
            flagged=sum(total("open",p+"_flagged") for p in ("narrow","wide"))
            stored=[sum(total(arm,p+"_stored_"+k) for p in ("narrow","wide") for k in KINDS) for arm in ("base","open")]
            count=sum(int(tr[n,"open"]["branch"])!=0 for n in inputs)
            lo,hi=paired_interval(pairs,0xb048+bits+len(panel))
            writer.writerow([panel,bits,len(inputs),count,flagged,*saved,*stored,total("base","all_polys"),total("open","all_polys"),
                             *(f"{t/1000:.3f}" for t in av),*(f"{t:.5f}" for t in (av[1]/av[0],lo,hi))])


if __name__ == "__main__":
    main()
