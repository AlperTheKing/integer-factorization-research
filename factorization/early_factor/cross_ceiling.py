"""Empirical ceiling for a dispatcher that chooses one complete measured run per integer."""
import json
from statistics import median
from collections import defaultdict
from cross_study import FACTORS, HERE, cases, digest, path, read_rows, save_rows

def main():
    audit = json.loads((HERE / "cross_audit.json").read_text())
    values = defaultdict(list)
    for rot in range(4):
        raw = path(rot)
        assert digest(raw)==audit["sha256"][raw.name]
        for r in read_rows(raw):
            if r["arm"] in FACTORS:
                assert r["status"]=="ok"
                values[r["arm"],r["id"]].append(int(r["external_ns"]))
    assert all(len(v)==4 for v in values.values())
    cells = {key:median(v) for key,v in values.items()}
    groups = {"terminal_with_native_early":("stock_paired","stock_q9"),
              "early_with_paired_terminal":("stock_paired","ecm_paired"),
              "all_four":tuple(FACTORS)}
    results = []
    inputs = cases()
    for tags in (("aa","ab"),("ac","ad")):
        ids = [i for i,v in inputs.items() if v["panel"] in tags]
        for name,methods in groups.items():
            fixed = min(methods,key=lambda a:sum(cells[a,i] for i in ids))
            best = {i:min(cells[a,i] for a in methods) for i in ids}
            delta = {i:cells[fixed,i]-best[i] for i in ids}
            top = max(ids,key=delta.get)
            baseline = sum(cells[fixed,i] for i in ids)
            oracle = sum(best.values())
            results.append(dict(panels="+".join(tags),method_set=name,n=len(ids),best_fixed=fixed,
                fixed_ms=baseline/len(ids)/1e6,oracle_ms=oracle/len(ids)/1e6,
                fixed_over_oracle=baseline/oracle,largest_saving_id=top,largest_saving_ms=delta[top]/1e6,
                largest_share=delta[top]/(baseline-oracle) if baseline>oracle else 0))
    save_rows(HERE/"cross_ceiling.tsv",results)
    for r in results:
        print(r["panels"],r["method_set"],round(r["fixed_over_oracle"],4),round(r["largest_share"],3))
if __name__=="__main__":
    main()
