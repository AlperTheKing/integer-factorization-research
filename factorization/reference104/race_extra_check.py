"""Independently check factor pairs, statistics, and per-shape-by-width rankings."""
import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path
import statistics
import sys


def records(path):
    opener = gzip.open if path.suffix==".gz" else open
    with opener(path,"rt") as src:
        return list(csv.DictReader(src,delimiter="\t"))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs",type=Path)
    parser.add_argument("study",type=Path)
    a=parser.parse_args()
    cert={r["n_hex"]:r for r in records(a.inputs) if r["panel"]!="warm"}
    assert len(cert)==288
    observed=defaultdict(list)
    for r in records(a.study/"race_extra-calls.tsv.gz"):
        hx=r["n_hex"]
        p,q=(int(r[k],16) for k in ("p_hex","q_hex"))
        assert 1<p<q and p*q==int(hx,16)
        assert all(r[k]==cert[hx][k] for k in ("p_hex","q_hex","panel","bits","shape","idx"))
        observed[r["arm"],hx].append((int(r["rep"]),int(r["wall_ns"]),int(r["cpu_ns"])))
    arms=sorted({arm for arm,_ in observed})
    assert len(arms)==7 and len(observed)==7*288
    med={}
    for k,rs in observed.items():
        assert sorted(r[0] for r in rs)==[0,1,2,3]
        med[k]=tuple(statistics.median(r[j] for r in rs) for j in (1,2))
    def report(arm,ids):
        return tuple(round(sum(med[arm,hx][i] for hx in ids)/len(ids)/1000,3) for i in (0,1))
    for row in records(a.study/"race_extra-summary.tsv"):
        ids=[hx for hx,r in cert.items() if row["scope"] in ("all",r["bits"],r["shape"],r["panel"])]
        assert len(ids)==int(row["inputs"])
        assert report(row["arm"],ids)==(float(row["wall_us"]),float(row["process_cpu_us"]))
    writer=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    writer.writerow(["bits","shape","inputs","place","arm","wall_us","process_cpu_us"])
    strata=sorted({(int(r["bits"]),r["shape"]) for r in cert.values()})
    assert len(strata)==12
    for w,shape in strata:
        ids=[hx for hx,r in cert.items() if int(r["bits"])==w and r["shape"]==shape]
        assert len(ids)==24
        ordered=sorted((report(arm,ids),arm) for arm in arms)
        for rank,((wall,cpu),arm) in enumerate(ordered,1):
            writer.writerow([w,shape,len(ids),rank,arm,wall,cpu])


if __name__=="__main__":
    main()
