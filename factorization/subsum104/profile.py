"""Generate or audit the standalone subset-sum split diagnostics on certified inputs.

run TIMINGS PROFILE RAW [--gp PATH] prepares the native driver's standard input.
summarize TIMINGS RAW reproduces the report without running a factorization.
"""
import argparse
import csv
import hashlib
import math
import os
import subprocess
import sys
import tempfile
from ast import literal_eval
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portfolio104"))
from analyze import read_results

MODES = ("original", "centered", "strip", "valuation")
COUNTERS = ("draws", "progressions", "candidates", "full", "partial", "duplicates",
            "pairs", "dependencies", "capacity_drops")


def require(test, message):
    if not test:
        raise ValueError(message)


def key(row):
    return int(row["seed"]), row["panel"], int(row["input_id"])


def timing(path):
    names, populations, _ = read_results(path)
    require(names[2] == "direct-KMPQS", "direct baseline ID mismatch")
    data = {}
    with path.open() as stream:
        rows = csv.DictReader((s for s in stream if not s.startswith("#")), delimiter="\t")
        for r in rows:
            if int(r["method_id"]) == 2:
                data[key(r)] = (int(r["n_hex"], 16), int(r["omega"]), int(r["least_factor_bits"]),
                                median(map(int, r["wall_ns"].split(","))))
    require(len(data) == sum(map(len, populations.values())), "timing join mismatch")
    return data


def certify(data, gp):
    script = ["default(factor_proven,1);", "default(nbthreads,1);",
              "ssproof(n)={my(f=factor(n),p=Vec(f[,1]),e=Vec(f[,2]));"
              'for(i=1,#p,if(!isprime(p[i]),error("nonprime")));print([n,p,e])};']
    script.extend(f"ssproof({n});" for n, *_ in data.values())
    result = subprocess.run([gp, "-qf"], input="\n".join(script) + "\n", capture_output=True,
                            text=True, check=True)
    require(not result.stderr.strip(), result.stderr)
    lines = result.stdout.strip().splitlines()
    require(len(lines) == len(data), "missing certified factorizations")
    out = {}
    for (k, entry), line in zip(data.items(), lines):
        n, primes, exponents = literal_eval(line)
        require(n == entry[0] and len(primes) == len(exponents), f"GP join mismatch {k}")
        out[k] = list(zip(primes, exponents))
        rough(entry, out[k])
    return out


def rough(entry, factors):
    n, omega, least, _ = entry
    require(factors and all(p >= 2 and e > 0 for p, e in factors) and
            [p for p, e in factors] == sorted({p for p, e in factors}) and
            math.prod(p**e for p, e in factors) == n and sum(e for p, e in factors) == omega
            and factors[0][0].bit_length() == least, "factor decomposition disagreement")
    large = [(p, e) for p, e in factors if p > 65521]
    q = math.prod(p**e for p, e in large)
    return q if q.bit_length() > 64 and sum(e for p, e in large) > 1 else 0


def run(args, data, digest):
    factors = certify(data, args.gp)
    native = []
    with tempfile.NamedTemporaryFile(mode="w", dir=args.raw.parent, prefix=args.raw.name + ".",
                                    delete=False) as out:
        temporary = Path(out.name)
    try:
        with temporary.open("w") as out:
            print(f"# timings_sha256={digest}", file=out)
            print("# fresh PARI factor_proven=1 and isprime on each distinct prime; p^e fields decimal", file=out)
            for k, entry in data.items():
                row = f"{k[0]}\t{k[1]}\t{k[2]}\t{entry[0]:x}"
                f = factors[k]
                print("# certified", row, ",".join(f"{p}^{e}" for p, e in f), sep="\t", file=out)
                native.append(f"{row}\t{rough(entry, f):x}")
            out.flush()
            subprocess.run([str(args.profile.resolve())], input="\n".join(native) + "\n",
                           text=True, stdout=out, check=True)
        summary(data, digest, temporary)
        os.replace(temporary, args.raw)
    finally:
        temporary.unlink(missing_ok=True)


def validated(path, data, digest):
    factors, bases, trials = {}, {}, defaultdict(dict)
    checks = []
    finished = []
    with path.open() as stream:
        def rows():
            for line in stream:
                if line.startswith("# certified\t"):
                    _, seed, panel, i, n, ps = line.rstrip().split("\t")
                    k = int(seed), panel, int(i)
                    require(k in data and k not in factors and int(n, 16) == data[k][0], "bad certification join")
                    factors[k] = [tuple(map(int, t.split("^"))) for t in ps.split(",")]
                    rough(data[k], factors[k])
                elif line.startswith("# timings_sha256="):
                    checks.append(line.strip().split("=")[1])
                elif line.startswith("# completed_inputs="):
                    finished.append(int(line.strip().split("=")[1]))
                elif not line.startswith("#"):
                    yield line
        for r in csv.DictReader(rows(), delimiter="\t"):
            k = key(r)
            q = rough(data[k], factors[k])
            require(int(r["n_hex"], 16) == data[k][0] and int(r["rough_hex"], 16) == q,
                    "probe/benchmark rough modulus disagreement")
            trial = {s: int(r[s]) for s in (*COUNTERS, "search_ns", "cached_base_ns", "plain_base_ns")}
            require(min(trial.values()) >= 0, "negative time/counter")
            d = trial["d"] = int(r["divisor_hex"], 16)
            require(not d or (1 < d < q and q % d == 0), "invalid emitted divisor")
            mode, limit = int(r["mode"]), int(r["draw_limit"])
            if r["kind"] != "search":
                require(k not in bases and r["kind"] == ("base" if q else "skip") and
                        (mode, limit) == (-1, 0) and not any(trial[s] for s in (*COUNTERS, "search_ns")),
                        "invalid base/skip row")
                require(q or not any(trial.values()), "skipped modulus incurred cost")
                bases[k] = trial
            else:
                tag = mode, limit
                require(k in bases and q and tag not in trials[k] and
                        trial["cached_base_ns"] == trial["plain_base_ns"] == 0 and 0 <= trial["draws"] <= limit,
                        "invalid search row")
                if bases[k]["d"]:
                    require(d == bases[k]["d"] and not any(trial[s] for s in (*COUNTERS, "search_ns")),
                            "invalid early split")
                else:
                    require(d or trial["draws"] == limit, "incomplete negative search")
                trials[k][tag] = trial
    require(checks == [digest] and finished == [len(data)] and factors.keys() == data.keys() == bases.keys(),
            "missing inputs, certification, completion or timing SHA-256")
    for k in data:
        q = rough(data[k], factors[k])
        limits = (1, 8, 64) if k[1] == "two-prime" else (1, 8)
        expected = {(mode, lim) for mode in range(4) for lim in limits} if q else set()
        require(trials[k].keys() == expected, f"missing search {k}")
        for mode in range(4) if q else ():
            for lo, hi in zip(limits, limits[1:]):
                a, b = (trials[k][mode, cap] for cap in (lo, hi))
                require(all(a[c] <= b[c] for c in COUNTERS), "nonnested search counters")
                if a["d"]:
                    require(a["d"] == b["d"] and all(a[c] == b[c] for c in COUNTERS),
                            "success differs across deterministic nested prefixes")
    return bases, trials


def summary(data, digest, path):
    bases, trials = validated(path, data, digest)
    print(f"Verified {len(data)} certified factorizations; benchmark SHA-256 {digest}")
    print("Times in microseconds. One standalone wall observation per input and mode/budget;"
          " direct-KMPQS is the median of six end-to-end wall observations on the same original input.")
    print("population\tinputs\teligible\tbase_splits\tmean_cached_base_us\tmean_plain_base_us\tmean_direct_eligible_us")
    groups = {}
    for pop in ("uniform", "three-prime", "two-prime"):
        population = [k for k in data if k[1] == pop]
        keys = groups[pop] = [k for k in population if trials[k]]
        print(pop, len(population), len(keys), sum(bool(bases[k]["d"]) for k in keys),
              *(f"{mean(bases[k][s] for k in keys)/1000:.3f}" for s in ("cached_base_ns", "plain_base_ns")),
              f"{mean(data[k][3] for k in keys)/1000:.3f}", sep="\t")
    print("Standalone search includes collector reset. Counts are totals across eligible inputs;"
          " matched-direct on hits is descriptive and includes complete factorization.")
    print("saved_budget_us is total direct time on hits divided by all eligible inputs, giving"
          " every success free completion and charging the direct fallback on misses.")
    print("population\tmode\tcap\teligible\tsplits\thit_pct\tmean_search_us\tmean_cached_plus_search_us\t"
          "direct_on_hits_us\tsaved_budget_us\t" + "\t".join(COUNTERS))
    for pop, keys in groups.items():
        for cap in ((1, 8, 64) if pop == "two-prime" else (1, 8)):
            for mode, name in enumerate(MODES):
                rows = [trials[k][mode, cap] for k in keys]
                hits = [k for k, r in zip(keys, rows) if r["d"]]
                search_ns = mean(t["search_ns"] for t in rows)
                print(pop, name, cap, len(keys), len(hits), f"{100*len(hits)/len(keys):.2f}",
                      f"{search_ns/1000:.3f}", f"{(search_ns+mean(bases[k]['cached_base_ns'] for k in keys))/1000:.3f}",
                      f"{mean(data[k][3] for k in hits)/1000:.3f}" if hits else "-",
                      f"{sum(data[k][3] for k in hits)/(1000*len(keys)):.3f}",
                      *(sum(r[c] for r in rows) for c in COUNTERS), sep="\t")
    print("Optimistic finite-corpus diagnostic: free complete answer on any observed split "
          "from any of the four paths; unchanged direct service on all other inputs.")
    print("population\tcap\tinputs\tunion_splits\tdirect_us\tremaining_us\tdirect/remaining")
    for pop in groups:
        keys = [k for k in data if k[1] == pop]
        total = sum(data[k][3] for k in keys)
        for cap in ((1,8,64) if pop == "two-prime" else (1,8)):
            hits = {k for k in keys if trials[k] and any(trials[k][m,cap]["d"] for m in range(4))}
            left = sum(data[k][3] for k in keys if k not in hits)
            print(pop, cap, len(keys), len(hits), f"{total/(1000*len(keys)):.3f}",
                  f"{left/(1000*len(keys)):.3f}", f"{total/left:.3f}" if left else "inf", sep="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    for cmd in ("run", "summarize"):
        sub = subs.add_parser(cmd)
        sub.add_argument("timings", type=Path)
        if cmd == "run":
            sub.add_argument("profile", type=Path)
            sub.add_argument("--gp", default="gp")
        sub.add_argument("raw", type=Path)
    args = parser.parse_args()
    data = timing(args.timings)
    digest = hashlib.sha256(args.timings.read_bytes()).hexdigest()
    if args.command == "run":
        run(args, data, digest)
    else:
        summary(data, digest, args.raw)


if __name__ == "__main__":
    main()
