"""Report censored and solved trajectories without dropping unsuccessful inputs."""
import csv
import sys
from collections import Counter,defaultdict
from pathlib import Path


def summary(ledger):
    groups=defaultdict(dict)
    for r in ledger:
        k=int(r["seed"]),int(r["polynomials"]),int(r["max_v"]),r["admission"]
        h,m=r["n_hex"],r["matrix"]
        if (h,m) in groups[k]: raise ValueError("duplicate row")
        groups[k][h,m]=r
    for k,records in groups.items():
        c=Counter()
        for hx in {h for h,m in records}:
            a,b=(records[hx,s] for s in ("merged","separate"))
            m,s,baseline,available=(int(a["positions_to_factor"]),int(b["positions_to_factor"]),
                                    int(a["native_first_position"]),int(a["allocated_slots"]))
            if s and (not m or s<m): raise ArithmeticError("rank monotonicity failure")
            if int(b["allocated_slots"])!=available: raise ValueError("matched budget disagreement")
            c["inputs"]+=1;c["merged_hits"]+=bool(m);c["separate_hits"]+=bool(s)
            c["native_hits_at_same_budget"]+=int(a["native_solved_same_budget"])
            c["merged_sooner_than_separate"]+=bool(m and (not s or m<s))
            c["merged_sooner_than_native"]+=bool(m and (not baseline or m<baseline))
            c["native_sooner_than_merged"]+=bool(0<baseline<=available and (not m or baseline<m))
            c["multiple_denominator_witness"]+=int(a["witness_denominators"])>1
            for nm in ("allocated_slots","primitive","duplicate_rational_keys","eligible"):
                c[nm]+=int(a[nm])
            if m and baseline:
                c["max_native_over_merged"]=max(c["max_native_over_merged"],baseline/m)
        yield [*k,*[round(c[s],6) for s in FIELDS[4:]]]


FIELDS=("seed polynomials max_v admission inputs allocated_slots primitive duplicate_rational_keys eligible "
        "merged_hits separate_hits native_hits_at_same_budget merged_sooner_than_separate "
        "merged_sooner_than_native native_sooner_than_merged multiple_denominator_witness max_native_over_merged").split()


if __name__=="__main__":
    writer=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    writer.writerow(FIELDS)
    for path in sys.argv[1:]:
        with Path(path).open() as f:
            writer.writerows(summary(csv.DictReader(f,delimiter="\t")))
