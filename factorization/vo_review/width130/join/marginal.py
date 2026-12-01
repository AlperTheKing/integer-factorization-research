"""Partition changes in full time by the observed fate of the old sieve fallback."""
from collections import defaultdict
import csv
from fractions import Fraction
import gzip
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def analyze(split, output):
    with (HERE / f"native/paths_{split}.tsv").open() as f:
        routes = {(int(r["idx"]), int(r["cap"])): r["root_method"]
                  for r in csv.DictReader(f,delimiter="\t") if r["split"] == split}
    samples = defaultdict(list)
    with gzip.open(HERE / f"bench/{split}.tsv.gz", "rt") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["arm"].startswith("join") and r["ok"] == "1":
                samples[(int(r["idx"]), int(r["arm"][4:]))].append(int(r["service_ns"]))
    med2 = {k:sum(sorted(values)[1:3]) for k, values in samples.items() if len(values) == 4}
    if med2.keys() != routes.keys():
        raise ValueError("route and timing rows differ")
    ids = sorted({i for i, cap in routes})
    for lo,hi in ((0,2),(2,4),(4,7),(7,11),(0,11)):
        groups = defaultdict(list)
        for i in ids:
            old, new = routes[i,lo], routes[i,hi]
            if old == "vo" and new == "ecm":
                group = "new_ecm_split"
            elif old == new == "vo":
                group = "still_needs_sieve"
            elif old == new and old in ("pm1","ecm","early"):
                group = "already_split"
            else:
                raise ValueError((split,i,lo,hi,old,new))
            groups[group].append(med2[i,lo] - med2[i,hi])
        for group in ("new_ecm_split","still_needs_sieve","already_split"):
            v = groups[group]
            output.writerow([split,lo,hi,group,len(v),str(Fraction(sum(v),2))])


if __name__ == "__main__":
    output = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    output.writerow(["split","shorter","longer","fate","inputs","total_ns_saved_by_longer"])
    for sample in ("train","holdout"):
        analyze(sample,output)
