"""Reconcile the independent square-relation audit and summarize equal-budget outcomes."""
import argparse
import csv
from collections import defaultdict
from statistics import median


def records(path):
    with open(path) as f:
        yield from csv.DictReader((s for s in f if not s.startswith("#")), delimiter="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bench")
    parser.add_argument("oracle", nargs="+")
    args = parser.parse_args()
    control = {r["n_hex"]: median(map(int,r["wall_ns"].split(",")))/1000
               for r in records(args.bench) if r["method"] == "0"}
    if len(control) != 132:
        raise ValueError("missing matched control observations")
    native = {(r["n_hex"],r["bound"],r["limit"],r["mode"]): r
              for r in records(args.bench) if int(r["bound"])}
    policies = defaultdict(list)
    matched = set()
    exhausted = 0
    for path in args.oracle:
        for r in records(path):
            mode, budget = int(r["mode"]), int(r["steps"])
            rows, rank, nullity, first = map(int,(r["rows"],r["rank"],r["nullity"],r["first_split"]))
            n, d = int(r["n_hex"],16), int(r["divisor_hex"],16)
            if rows-rank != nullity or first > budget or bool(first) != bool(d) or d and n%d:
                raise ValueError("invalid oracle record")
            policies[r["policy"],int(r["B"]),budget,mode].append(r)
            key = (r["n_hex"],r["B"],r["steps"],r["mode"])
            if r["policy"] != "one-large" or key not in native:
                continue
            t = native[key]
            div = int(t["divisor_hex"],16)
            if (key in matched or [r["k1"],r["k2"],first or budget,d] !=
                [t["k0"],t["k1"],int(t["steps"]),min(div,n//div) if div else 0]):
                raise ValueError("native/oracle first proper split differs")
            if not div:
                if rows != int(t["smooth"])+int(t["partials"]) or nullity != int(t["dependencies"]):
                    raise ValueError("native/oracle rank accounting differs")
                exhausted += 1
            matched.add(key)
    if matched != set(native) or len(matched) != 132*7:
        raise ValueError("native cases missing")
    print(f"# Verified first splits and multipliers on {len(matched)} cells, including exact rank on {exhausted} exhausted cells.")
    print("policy\tB\tsteps\tmode\tinputs\tsplits\tseed1_splits\tseed2_splits\tinputs_with_dependencies\tnullity_sum\tmax_hit_bits")
    hits = {}
    for key, rows in sorted(policies.items()):
        if len({r["n_hex"] for r in rows}) != 132 or len(rows) != 132:
            raise ValueError("incomplete or duplicate oracle policy")
        win = [r for r in rows if int(r["first_split"])]
        hits[key] = {r["n_hex"]:int(r["first_split"]) for r in win}
        print(*key,len(rows),len(win),*[sum(int(r["seed"]) == seed for r in win) for seed in (104801,104803)],
              sum(int(r["nullity"])>0 for r in rows),sum(int(r["nullity"]) for r in rows),
              max((int(r["bits"]) for r in win),default=0),sep="\t")
    for key in sorted(hits):
        tech, b, steps, mode = key
        if mode != 2:
            continue
        once, separate = [hits[tech,b,steps,m] for m in (0,1)]
        pooled = hits[key]
        if any(n not in pooled or pooled[n]>s for n,s in separate.items()):
            raise ValueError("joint span lost a separate solution")
        only = sorted(pooled.keys() - separate.keys())
        new = [n for n in only if n not in once]
        earlier = sum(pooled[n]<s for n,s in separate.items())
        print(f"# {tech} B={b} steps={steps}: {len(only)} shared-only vs isolated, "
              f"{len(new)} additional vs both isolated and full-budget single, "
              f"{earlier} shared earlier among isolated hits.")
    total = sum(control.values())
    for key in sorted(k for k in hits if k[-1] == 0):
        tag, bound, steps, _ = key
        union = set().union(*(s.keys() for k,s in hits.items() if k[:3]==key[:3]))
        cost = sum(t for n,t in control.items() if n not in union)
        print(f"# {tag} B={bound} steps={steps}: {len(union)} hits across modes; free hits / "
              f"unchanged misses, {cost/len(control):.3f} us vs {total/len(control):.3f} us, {total/cost:.4f}x.")
    union = set().union(*(s.keys() for s in hits.values()))
    cost = sum(t for n,t in control.items() if n not in union)
    print(f"# All supplied policies: {len(union)} distinct hits; free hits / unchanged misses "
          f"{cost/len(control):.3f} us vs {total/len(control):.3f} us, {total/cost:.4f}x.")


if __name__ == "__main__":
    main()
