"""Summarize graph replay and audit a widened survivor stream against the native stream."""
import argparse
import csv
from pathlib import Path

from graph import POLICIES, require


def table(path):
    with path.open() as src:
        return list(csv.DictReader((line for line in src if not line.startswith("#")), delimiter="\t"))


def by_policy(path, native):
    groups = {k: {} for k in POLICIES}
    for row in table(path):
        n = int(row["n_hex"], 16)
        policy = row["policy"]
        require(n in native and policy in groups and n not in groups[policy], "invalid policy record")
        original = native[n]
        for key, target in (("polynomials", "polynomials"), ("native_solves", "solves"), ("attempts", "attempts")):
            require(row[key] == original[target], "stock schedule differs")
        if policy == "stock":
            require(row["kept"] == original["stored"], "stock accepted row count differs")
        require(int(row["kept"]) == sum(int(row[k]) for k in ("full", "one_lp", "two_lp", "more_lp")),
                "relation categories differ")
        d = int(row["divisor_hex"],16)
        require(1 < d < n and n % d == 0, "invalid factor witness")
        groups[policy][n] = row
    require(groups["stock"] and all(g.keys() == groups["stock"].keys() for g in groups.values()),
            "missing policy/input pair")
    return groups


def summarize(name, data, ids):
    print(f"# {name}: numbers of polynomial batches and survivors at the END of the first successful polynomial.")
    print("policy inputs scheduled_poly scanned_all unique_kept full one_lp two_lp more_lp dependencies "
          "first_dep_poly first_split_poly first_split_surv first_split_poly_pct faster_than_one".replace(" ", "\t"))
    for policy in POLICIES:
        rows = [data[policy][n] for n in ids]
        def total(key):
            return sum(int(row[key]) for row in rows)
        faster = sum(int(data[policy][n]["first_split_poly"]) < int(data["one"][n]["first_split_poly"])
                     for n in ids)
        print(policy, len(rows), *(total(k) for k in ("polynomials", "survivors", "kept", "full", "one_lp",
              "two_lp", "more_lp", "dependencies", "first_dep_poly", "first_split_poly", "first_split_surv")),
              f'{100*total("first_split_poly")/total("polynomials"):.3f}', faster, sep="\t")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("native_counts",type=Path)
    ap.add_argument("stock",type=Path)
    ap.add_argument("expanded",nargs="?",type=Path)
    args = ap.parse_args()
    native = {int(r["n_hex"],16):r for r in table(args.native_counts)}
    stock = by_policy(args.stock,native)
    require(stock["stock"].keys() == native.keys(), "stock corpus incomplete")
    require(all(stock["stock"][n]["survivors"] == native[n]["survivors"] for n in native),
            "stock scan survivor count differs")
    summarize("Stock threshold, all inputs", stock, native.keys())
    if args.expanded is None:
        return
    wide = by_policy(args.expanded,native)
    ids = wide["stock"].keys()
    for n in ids:
        a,b=stock["stock"][n],wide["stock"][n]
        require(all(a[k] == b[k] for k in ("kept","dependencies","first_dep_poly","first_split_poly")) and
                int(b["survivors"]) >= int(a["survivors"]), "widened scan changes native control")
    summarize("Stock threshold on matched subset", stock, ids)
    summarize("Relaxed threshold on matched subset", wide, ids)
    print("# Cost in scanned candidates includes rejected rows and duplicates at each completed batch.")
    print("scan\tpolicy\tinputs\tfirst_split_poly\tfirst_split_surv\tearlier_than_stock_policy_native_scan\t"
          "poly_vs_stock\tscanned_vs_stock")
    baseline = stock["stock"]
    for scan, groups in (("stock",stock),("relaxed",wide)):
        for k in POLICIES:
            def summed(policy,col):
                return sum(int(policy[n][col]) for n in ids)
            poly, surv = (summed(groups[k],col) for col in ("first_split_poly","first_split_surv"))
            earlier = sum(int(groups[k][n]["first_split_poly"]) < int(baseline[n]["first_split_poly"])
                          for n in ids)
            print(scan,k,len(ids),poly,surv,earlier,f'{poly/summed(baseline,"first_split_poly"):.4f}',
                  f'{surv/summed(baseline,"first_split_surv"):.4f}',sep="\t")


if __name__ == "__main__":
    main()
