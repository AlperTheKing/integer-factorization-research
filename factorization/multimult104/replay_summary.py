"""Compare merged, separate, and unlimited rank-one scans at equal physical work."""
import argparse
import csv
from collections import Counter
from pathlib import Path
from replay import trace,prepare,replay


def historical(path,labels):
    out={}
    for head,polys,status in trace(path,1,False):
        hx=head[-1]; n=int(hx,16)
        prepare(n,{1:polys,2:[],3:[],4:[]},False)
        r=replay(n,polys,"merged")
        if not r[0] or tuple(r[8:10])!=labels[hx]:
            raise ValueError("unresolved or incorrect full historical rank-one reference")
        out[hx]=r[4]
    return out


FIELDS=("seed admission policy inputs available merged_hits separate_hits rank1_hits_at_same_budget "
        "merged_only_vs_separate merged_sooner_vs_separate merged_sooner_vs_rank1 rank1_sooner_vs_merged "
        "solved_at_same_rank1_position both_merged_rank1_hit sum_merged_positions_common sum_rank1_positions_common "
        "known_rank1_positions_all sum_schedule_positions").split()


def compare(records,rank1):
    keyed={(r["n_hex"],r["policy"],r["matrix"]):r for r in records}
    hexes=sorted({r["n_hex"] for r in records})
    if set(hexes)!=set(rank1): raise ValueError("missing rank-one reference")
    for name in dict.fromkeys(r["policy"] for r in records):
        c=Counter()
        for hx in hexes:
            a,b=(keyed[hx,name,m] for m in ("merged","separate"))
            if (a["schedule_positions"],a["available"])!=(b["schedule_positions"],b["available"]):
                raise ValueError("mismatched work budgets")
            if not int(a["available"]): continue
            c["available"]+=1
            m,s,cap=(int(a["positions_to_factor"]),int(b["positions_to_factor"]),int(a["schedule_positions"]))
            r=rank1[hx]
            rwithin=r<=cap
            c["sum_schedule_positions"]+=cap
            c["known_rank1_positions_all"]+=r
            c["merged_hits"]+=bool(m)
            c["separate_hits"]+=bool(s)
            c["rank1_hits_at_same_budget"]+=rwithin
            if s and (not m or m>s): raise ValueError("separate graph violated merged rank monotonicity")
            c["merged_only_vs_separate"]+=bool(m and not s)
            c["merged_sooner_vs_separate"]+=bool(m and (not s or m<s))
            c["merged_sooner_vs_rank1"]+=bool(m and m<r)
            c["rank1_sooner_vs_merged"]+=bool(rwithin and (not m or r<m))
            c["solved_at_same_rank1_position"]+=bool(m and m==r)
            if m and rwithin:
                c["both_merged_rank1_hit"]+=1
                c["sum_merged_positions_common"]+=m
                c["sum_rank1_positions_common"]+=r
        yield [records[0]["seed"],records[0]["admission"],name,len(hexes),*[c[k] for k in FIELDS[4:]]]


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ("native_ledger","historical_trace","labels","u4_ledger","unrestricted_r1","output"):
        ap.add_argument(arg,type=Path)
    o=ap.parse_args()
    with o.labels.open() as f:
        labels={r["n_hex"]:tuple(sorted((int(r["p_hex"],16),int(r["q_hex"],16))))
                for r in csv.DictReader(f,delimiter="\t")}
    native=historical(o.historical_trace,labels)
    with o.unrestricted_r1.open() as f:
        full={r["n_hex"]:int(r["positions_to_factor"]) for r in csv.DictReader(f,delimiter="\t")}
    with o.output.open("w") as out:
        w=csv.writer(out,delimiter="\t",lineterminator="\n");w.writerow(FIELDS)
        for ledger,base in ((o.native_ledger,native),(o.u4_ledger,full)):
            with ledger.open() as f:
                w.writerows(compare(list(csv.DictReader(f,delimiter="\t")),base))
