"""Exact radius necessary under free per-input rational-multiplier selection."""
import argparse
from collections import defaultdict
from pathlib import Path
from coverage import minimum,records
from coverage_opt import time_weights


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("old_inputs",type=Path)
    ap.add_argument("new_inputs",type=Path)
    ap.add_argument("old_timing",type=Path)
    ap.add_argument("new_timing",type=Path)
    args=ap.parse_args()
    times=time_weights((args.old_timing,args.new_timing))
    cases={}
    groups=defaultdict(list)
    for f in (args.old_inputs,args.new_inputs):
        for row in records(f):
            if row.get("panel","ordinary")!="ordinary":
                continue
            n,p,q=[int(row[k],16) for k in ("n_hex","p_hex","q_hex")]
            cases[n]=p,q
            groups[f.stem].append(n)
            groups["pooled"].append(n)
    assert set(cases)==set(times)
    print("corpus","inputs","K","target","minimum_terms_per_oracle_multiplier","splits_at_threshold",
          "weighted_speedup_before","weighted_speedup_at",sep="\t")
    for K in (1,255,4095,65535,1048575):
        radius={n:minimum(p,q,K)[0]+1 for n,(p,q) in cases.items()}
        for group,ns in groups.items():
            ordered=defaultdict(list)
            for n in ns:
                ordered[radius[n]].append(n)
            total=sum(times[n] for n in ns)
            remain=total
            count=0
            for L,keys in sorted(ordered.items()):
                old=remain
                remain-=sum(times[n] for n in keys)
                count+=len(keys)
                for target in (2,5,10,20):
                    if target*remain<=total<target*old:
                        print(group,len(ns),K,target,L,count,f"{total/old:.5f}",
                              f"{total/remain:.5f}" if remain else "infinite",sep="\t")


if __name__=="__main__":
    main()
