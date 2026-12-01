"""Verify eight complete calls per arm/input and the polynomial-count comparisons."""
import csv
import argparse
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def table(name):
    with (HERE/name).open() as stream:
        return list(csv.DictReader(stream,delimiter="\t"))


def prefixes():
    grouped=defaultdict(dict)
    for name in ("full_rank.tsv","confirmation_rank.tsv"):
        for row in table(name):
            grouped[int(row["idx"])][row["mode"]]=row
    result={}
    for idx,rows in grouped.items():
        assert set(rows)=={"stored","selected","high_bit","all"}
        used=[1+int(rows[name]["first_prod_poly"]) for name in ("stored","selected","high_bit","all")]
        assert used[0]==int(rows["stored"]["polynomials"]) and used==sorted(used,reverse=True)
        result[idx]=used
    return result


def main(panel):
    counts=prefixes()
    raw=defaultdict(list)
    schedule=defaultdict(dict)
    primary = panel == "primary"
    for r in table("replay_calls.tsv" if primary else "confirmation_calls.tsv"):
        idx,rep,slot=map(int,(r["idx"],r["pass"],r["slot"]))
        assert r["a4_p"] in ("1","2") and r["a4_q"] in ("1","2")
        key=idx,rep
        assert slot not in schedule[key]
        schedule[key][slot]=r["arm"]
        raw[idx,r["arm"]].append(int(r["complete_ns"]))
    w=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    w.writerow(["idx","stock_polys","perfect_polys","base_ms","msiqs_ms","paint_ms","prepaid_ms",
                "base_over_prepaid","base_over_paint","break_even_ns_per_perfect_coordinate"])
    for idx in ((0,1) if primary else range(2,8)):
        for slot in range(4):
            assert len({schedule[idx,rep][slot] for rep in range(8)})==4
        timings=[statistics.median(raw[idx,name]) for name in ("base","msiqs","paint","prepaid")]
        assert all(len(raw[idx,name])==8 for name in ("base","msiqs","paint","prepaid"))
        stock,perfect=counts[idx][0],counts[idx][-1]
        t_base,_,t_paint,t_prepaid=timings
        w.writerow([idx,stock,perfect,*(f"{t/1e6:.5f}" for t in timings),
                    f"{t_base/t_prepaid:.4f}",f"{t_base/t_paint:.4f}",
                    f"{(t_base-t_prepaid)/(10240*perfect):.4f}"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--panel",choices=("primary","confirmation"),default="primary")
    main(parser.parse_args().panel)
