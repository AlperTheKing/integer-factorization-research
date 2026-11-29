"""Join measured CM front-end events to the checked full-factorization corpus."""
import argparse
import csv
import math
from collections import Counter
from pathlib import Path
from statistics import median
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portfolio104"))
from analyze import read_results
from ceiling import certify_with_pari, parse_factors

HEADER = "input_id n_hex method_id attempted_hex divisor_hex prime_factors_hex_pow_decimal cm_stage".split()
PANELS = ("uniform", "three-prime", "two-prime")
FIRST = {2: "one-Edwards-then-size", 8: "CM2-ordinary", 9: "CM2-folded",
         10: "CM3-ordinary", 11: "CM3-folded"}
SECOND = dict(enumerate(("CM2-folded", "CM2-square-index", "CM3-folded", "CM3-square-index",
                         "iso2-ordinary", "iso2-mapped", "iso2-wide", "iso3-ordinary",
                         "iso3-mapped", "iso3-wide"), 8))


def verified_inputs(path):
    names, cohorts, panels = read_results(path)  # Checks hashes, IDs, samples, panels and method rows.
    with path.open() as f:
        rows = csv.DictReader((s for s in f if not s.startswith("#")), delimiter="\t")
        identities = [(int(r["seed"]), r["panel"], int(r["input_id"]), int(r["n_hex"],16))
                      for r in rows if r["method_id"] == "0"]
    data = {}
    for panel, cases in cohorts.items():
        keys = sorted(k for k in identities if k[1] == panel)
        for key, case in zip(keys, cases, strict=True):
            if key in data or key[3] != case.n:
                raise ValueError(f"timing identity does not match verified case: {key}")
            data[key] = case
    if set(cohorts) != set(PANELS) or names.get(3) != "YAFU-size-KMPQS":
        raise ValueError("expected the registered CM populations and completion service")
    # The probe reads the timing inputs in method-0 file order. Every profile
    # row must independently identify the same n; profile row order is irrelevant.
    return names, [(key, data[key]) for key in identities], panels


def audit(path, inputs, methods, gp):
    hits = [{} for _ in inputs]
    reference = {}
    primes = set()
    with path.open() as f:
        rows = csv.DictReader((s for s in f if not s.startswith("#")), delimiter="\t")
        if rows.fieldnames != HEADER:
            raise ValueError("unexpected probe columns")
        for row in rows:
            i, m, stage = (int(row[k]) for k in ("input_id","method_id","cm_stage"))
            if not 0 <= i < len(inputs) or m not in methods or m in hits[i]:
                raise ValueError(f"invalid or duplicate profile identity: {i},{m}")
            key, case = inputs[i]
            n, attempted, d = (int(row[k],16) for k in ("n_hex","attempted_hex","divisor_hex"))
            factors = parse_factors(row["prime_factors_hex_pow_decimal"])
            if n != key[3] or not factors or math.prod(p**e for p,e in factors.items()) != n:
                raise ValueError(f"input or factor product mismatch: {i},{m}")
            if sum(factors.values()) != case.omega or min(factors).bit_length() != case.least_bits:
                raise ValueError(f"timed factor metadata mismatch: {i},{m}")
            if factors != reference.setdefault(i, factors):
                raise ValueError(f"factorization changed across methods: {i},{m}")
            rough = math.prod(p**e for p,e in factors.items() if p > 65521)
            multiplicity = sum(e for p,e in factors.items() if p > 65521)
            eligible = rough if rough.bit_length() > 64 and multiplicity >= 2 else 0
            if attempted != eligible or (d and not (1 < d < attempted and attempted % d == 0)):
                raise ValueError(f"wrong initial residual or invalid proper divisor: {i},{m}")
            if not d or m == 2:
                valid_stages = (0,)
            else:
                valid_stages = (1,2,3,4) if methods[m].endswith(("folded","mapped")) else (1,2,3)
            if stage not in valid_stages:
                raise ValueError(f"invalid stage for observed split: {i},{m}")
            hits[i][m] = (attempted, d, stage)
            primes.update(factors)
    if any(set(row) != methods.keys() for row in hits):
        raise ValueError("missing input or method in probe")
    certify_with_pari(gp, primes)
    return hits, len(primes)


def report(names, inputs, methods, pairs, hits):
    groups = {p: [i for i,(key,_) in enumerate(inputs) if key[1] == p] for p in PANELS}
    groups["pooled"] = list(range(len(inputs)))
    print("Observed first-attempt proper splits. Stage 0 on an Edwards hit is unclassified.")
    print("population\tmethod\tinputs\treached\thits\tmisses_on_reached\tstage0\tstage1\tstage2\tstage3\tstage4")
    for group, ids in groups.items():
        for m, name in methods.items():
            reached = sum(bool(hits[i][m][0]) for i in ids)
            stages = Counter(hits[i][m][2] for i in ids if hits[i][m][1])
            n = sum(stages.values())
            print(group,name,len(ids),reached,n,reached-n,*(stages[s] for s in range(5)),sep="\t")
    print("\nPaired outcomes on reached inputs. Stage counts are ordered 1,2,3,4.")
    print("population\tbaseline\tcandidate\tneither\tboth\tgained\tlost\tnet\tboth_different_divisor"
          "\tgained_by_stage\tlost_by_stage")
    for group, ids in groups.items():
        for a,b in pairs:
            gain,loss = Counter(),Counter()
            both = neither = different = 0
            for i in ids:
                r,d,s = hits[i][a]
                _,e,t = hits[i][b]
                if not r: continue
                if d and e:
                    both += 1
                    different += int(d != e)
                elif d: loss[s] += 1
                elif e: gain[t] += 1
                else: neither += 1
            g,l = sum(gain.values()),sum(loss.values())
            print(group,methods[a],methods[b],neither,both,g,l,g-l,different,
                  *(",".join(str(c[s]) for s in range(1,5)) for c in (gain,loss)),sep="\t")
    print("\nConditional hindsight diagnostic. Observed splits from any listed CM method cost zero. "
          "Each miss is charged its observed six-sample median for the fallback or the cheapest measured "
          "complete method on that input. These are hypothetical costs. Times are us/input.")
    print("clock\tpopulation\tinputs\tcm_union\tbest_fixed\tbest_fixed_us\tfallback_us\tzero_then_fallback_us"
          "\tfallback/zero_then_fallback\tzero_then_cheapest_us\tbest_fixed/zero_then_cheapest")
    cm = [m for m in methods if m != 2]
    for clock,label in enumerate(("wall","cpu")):
        for group,idx in groups.items():
            union = {i for i in idx if any(hits[i][m][1] for m in cm)}
            med = {i: {m: median(v[clock]) for m,v in inputs[i][1].samples.items()} for i in idx}
            totals = {m: sum(med[i][m] for i in idx) for m in names}
            fixed = min(totals,key=lambda m: (totals[m],m))
            cost = sum(med[i][3] for i in idx if i not in union)
            ideal = sum(min(med[i].values()) for i in idx if i not in union)
            scale = 1000 * len(idx)
            print(label,group,len(idx),len(union),names[fixed],f"{totals[fixed]/scale:.3f}",
                  f"{totals[3]/scale:.3f}",f"{cost/scale:.3f}",
                  f"{totals[3]/cost:.3f}" if cost else "inf",f"{ideal/scale:.3f}",
                  f"{totals[fixed]/ideal:.3f}" if ideal else "inf",sep="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("timing",type=Path)
    parser.add_argument("probe",type=Path)
    parser.add_argument("--gp",default="gp",help="PARI/GP for rigorous primality checks")
    args = parser.parse_args()
    names,inputs,panels = verified_inputs(args.timing)
    methods,pairs = ((FIRST, ((8,9),(10,11))) if len(names) == 12 else
                     (SECOND, ((9,8),(11,10),(12,13),(14,13),(15,16),(17,16))))
    if any(names.get(i) != name for i,name in methods.items()):
        raise ValueError("unrecognized profile methods in timing corpus")
    hits,nprimes = audit(args.probe,inputs,methods,args.gp)
    print(f"Verified {panels} panel hashes, {len(inputs)} input identities, {len(inputs)*len(methods)} "
          f"probe rows, and {nprimes} distinct prime factors with PARI isprime.")
    report(names,inputs,methods,pairs,hits)


if __name__ == "__main__":
    main()
