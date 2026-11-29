"""Sum exact collection work until the first proper square congruence."""
import argparse
from collections import defaultdict
from pathlib import Path
from bench_report import records
from fusion import BUDGETS


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("results",type=Path)
    args=ap.parse_args()
    data=defaultdict(dict)
    for r in records(args.results):
        n=int(r["n_hex"],16)
        key=r["family"],int(r["cf_steps"])
        assert n not in data[key] and key[0] in ("half","integer") and key[1] in BUDGETS
        used=int(r["cf_steps_used"])
        assert 0<=used<=key[1] and (r["source"]=="cf")==(int(r["first_polynomial"])==0)
        assert n%int(r["factor_hex"],16)==0
        data[key][n]=r
    ns=set(data["integer",0])
    assert len(data)==2*len(BUDGETS) and len(ns)==198 and all(set(rows)==ns for rows in data.values())
    print("group","family","budget","inputs","first_poly_sum","survivors_sum",
          "base/fused_polys","base/fused_survivors","improved_inputs","cf_alone",
          "early_via_mixed_rows","cf_steps_used","eligible_cf_rows_in_budget",sep="\t")
    for group,low,high in (("all",72,104),("72-79",72,79),("80-87",80,87),("88-95",88,95),("96-104",96,104)):
        keys=sorted(n for n in ns if low<=int(data["integer",0][n]["bits"])<=high)
        for family in ("integer","half"):
            base=data[family,0]
            for cap in BUDGETS:
                rows=data[family,cap]
                totals=[sum(int(rr[n][name]) for n in keys)
                        for rr in (base,rows) for name in ("first_polynomial","first_survivors")]
                bp,bs,pp,ss=totals
                gains=sum(int(rows[n]["first_polynomial"])<int(base[n]["first_polynomial"]) for n in keys)
                single=sum(rows[n]["source"]=="cf" for n in keys)
                assert single<=gains
                print(group,family,cap,len(keys),pp,ss,f"{bp/pp:.4f}" if pp else "all-CF",
                      f"{bs/ss:.4f}" if ss else "all-CF",gains,single,gains-single,
                      sum(int(rows[n]["cf_steps_used"]) for n in keys),
                      sum(int(rows[n]["eligible_cf_rows"]) for n in keys),sep="\t")


if __name__=="__main__":
    main()
