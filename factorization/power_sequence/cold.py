"""One complete factorization per fresh process with a warm OS file cache."""
import argparse
from collections import defaultdict
import json
import math
import os
from pathlib import Path
import random
import resource
import statistics
import subprocess
import time

from broad_run import A4, ARMS, BRENT, BROAD, DRIVER, HERE, IMAGE, RUST, SEEDS, SEQ
from mapped_prime_build import BINARY, OUT, TABLE, file_sha
from panels import read_rows, save_rows
from study import canon, freeze, sha


FAMILIES = ("large-base", "composite-multiplier", "above28", "uniform")
CANDIDATES = ("broad_full_brent", "layered")
REFERENCES = ("pari", "mapped_prefix", "mapped_gcd")
METHODS = {
    **{m: ARMS[m] for m in (*CANDIDATES, "pari")},
    "mapped_prefix": ("res1", OUT / BINARY),
    "mapped_gcd": ("res2", OUT / BINARY),
}
RESIDENT = {m: {"mapped_prefix": "prefix28", "mapped_gcd": "gcd28"}.get(m, m) for m in METHODS}
ROTATIONS = range(3)
CALLS = HERE / "cold_calls.tsv.gz"
PINS = HERE / "cold_pins.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(name):
    return json.loads((HERE / name).read_text())


def select_cases():
    cases = {}
    for panel in SEEDS:
        for row in read_rows(HERE / f"{panel}_inputs.tsv.gz"):
            if (row["family"] not in FAMILIES or row["cell"] != "2"
                    or row["role"] != "formal" or not row["id"].endswith("-0")):
                continue
            ident = row["id"]
            require(ident == f"{panel}-{row['family']}-2-0" and ident not in cases, ident)
            vector = row["factors"]
            factors = [(int(p, 16), int(e)) for p, e in
                       (token.split("^") for token in vector.split(","))]
            n = int(row["n_hex"], 16)
            require(canon(vector) == vector and math.prod(p**e for p, e in factors) == n, ident)
            require(int(row["bits"]) == n.bit_length() and
                    math.gcd(*(e for _, e in factors)) == int(row["max_exponent"]), ident)
            cases[ident] = dict(row, panel=panel, output_sha256=sha(vector.encode()),
                                factor_count=len(factors))
    require(set(cases) == {f"{p}-{f}-2-0" for p in SEEDS for f in FAMILIES}, "case coverage")
    return cases


def jobs(cases, rotation):
    order = [(ident, method) for ident in sorted(cases) for method in METHODS]
    random.Random(f"wide-primorial-cold-v1/{rotation}").shuffle(order)
    return order


def resident_output(cases):
    by_method = {v: k for k, v in RESIDENT.items()}
    results = {}
    for panel in SEEDS:
        for row in read_rows(HERE / f"{panel}_calls.tsv.gz"):
            if row["id"] not in cases or row["cap"] != "1" or row["method"] not in by_method:
                continue
            key = (row["id"], by_method[row["method"]], int(row["rotation"]))
            require(key not in results and row["role"] == "formal", f"duplicate/invalid resident {key}")
            results[key] = row
    require(len(results) == len(cases) * len(METHODS) * len(ROTATIONS), "incomplete resident blocks")
    return results


def pin_manifest(cases):
    resident = read_json("broad_pins.json")["hashes"]
    mapped = read_json("mapped_prime_build.json")["sha256"]
    generation = read_json("mapped_prime_generation.json")
    table = Path(os.environ.get("SEQUENCE_PRIMORIAL_FILE", OUT / TABLE)).resolve()
    native = OUT / BINARY
    hashes = {}
    for entry in [DRIVER, A4, RUST, BRENT, IMAGE, SEQ, BROAD, *(HERE / f"{p}_inputs.tsv.gz" for p in SEEDS)]:
        hashes[entry.name] = file_sha(entry)
        require(hashes[entry.name] == resident[entry.name], f"resident pin {entry}")
    hashes[native.name] = file_sha(native)
    require(hashes[native.name] == mapped[native.name], f"mapped pin {native}")
    require(table.stat().st_size == generation["file_bytes"] and
            file_sha(table) == generation["sha256"], f"wrong primorial table {table}")
    require(generation["generator_sha256"] == mapped["mapped_prime_generate"], "generator pin")
    for name in ("cold.py", "cold_protocol.md", "broad_pins.json", "mapped_prime_build.json",
                 "broad_image_build.json", "precompute.py", *(f"{p}_calls.tsv.gz" for p in SEEDS)):
        hashes[name] = file_sha(HERE / name)
    pins = dict(hashes=hashes, primorial_sha256=generation["sha256"],
                arm_tokens={m: [token, lib.name] for m, (token, lib) in METHODS.items()},
                cases=sorted(cases), cap=1, rotations=list(ROTATIONS))
    return table, pins


def file_identity(path):
    stat = path.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


def validate(row, case, resident):
    key = (row["id"], row["method"], int(row["rotation"]))
    method = row["method"]
    d = int(row["divisor_hex"], 16)
    n = int(case["n_hex"], 16)
    expected_exponent = 1 if method == "pari" else int(case["max_exponent"])
    expected_attempt = method != "pari" and n.bit_length() >= 192 and expected_exponent == 1
    require(row["family"] == case["family"] and row["panel"] == case["panel"] and
            int(row["cap"]) == 1 and int(row["brent_seed"]) ==
            SEEDS[case["panel"]] + int(row["rotation"]) * 5689, f"settings {key}")
    require(row["output_sha256"] == case["output_sha256"] and
            int(row["a4_calls"]) == case["factor_count"], f"final vector/A4 {key}")
    require(int(row["exponent"]) == expected_exponent and int(row["attempt"]) == expected_attempt
            and bool(int(row["pieces"])) == bool(d) and (not d or 1 < d < n and n % d == 0), f"probe {key}")
    for k in ("exponent", "attempt", "pieces", "divisor_hex", "output_sha256", "a4_calls"):
        other = "calls" if k == "a4_calls" else k
        require(str(row[k]) == resident[other], f"resident {k} mismatch {key}")
    require(int(row["external_ns"]) >= int(row["internal_ns"]) + int(row["setup_ns"])
            and int(row["peak_rss"]) >= int(row["initial_rss"]) > 0, f"clock/RSS {key}")
    require(all(int(row[k]) >= 0 for k in ("child_cpu_ns", "internal_cpu_ns", "stage_ns",
            "probe_ns", "factor_ns", "a4_ns")) and int(row["internal_ns"]) > 0, f"negative cost {key}")


def measure(cases, expected, table):
    rows = []
    identity = file_identity(table)
    for rot in ROTATIONS:
        for index, (ident, method) in enumerate(jobs(cases, rot)):
            case = cases[ident]
            token, lib = METHODS[method]
            seed = SEEDS[case["panel"]] + rot * 5689
            env = dict(os.environ, RESIDUE_LIB=str(lib), PROBE_ROTATION_SEED=str(seed),
                       SEQUENCE_IMAGE_LIB=str(IMAGE), SEQUENCE_BRENT_LIB=str(BRENT),
                       SEQUENCE_BROAD_LIB=str(BROAD), SEQUENCE_PRIMORIAL_FILE=str(table))
            cmd = [str(DRIVER), token, "1", str(RUST), str(A4)]
            data = (case["n_hex"] + "\n").encode()
            pre = resource.getrusage(resource.RUSAGE_CHILDREN)
            start = time.perf_counter_ns()
            proc = subprocess.run(cmd, input=data, capture_output=True, env=env, timeout=180)
            elapsed = time.perf_counter_ns() - start
            post = resource.getrusage(resource.RUSAGE_CHILDREN)
            if proc.returncode:
                raise RuntimeError((ident, method, rot, proc.returncode, proc.stderr, proc.stdout[-300:]))
            first, output, last = proc.stdout.decode("ascii").splitlines()
            s, setup, initial = first.split("\t")
            tag, peak = last.split("\t")
            (r, wall, cpu, stage, factor, a4, exponent, checks, vector,
             attempt, divisor, search, pieces) = output.split("\t")
            require((s, r, tag, vector) == ("setup", "row", "rss", case["factors"]), f"bad output {ident}")
            child_cpu = (post.ru_utime - pre.ru_utime) + (post.ru_stime - pre.ru_stime)
            row = dict(id=ident, panel=case["panel"], family=case["family"], cap=1, method=method,
                       rotation=rot, order=index, brent_seed=seed, external_ns=elapsed, setup_ns=setup,
                       internal_ns=wall, child_cpu_ns=round(child_cpu * 1e9), internal_cpu_ns=cpu,
                       stage_ns=stage, probe_ns=search, factor_ns=factor, a4_ns=a4, initial_rss=initial,
                       peak_rss=peak, a4_calls=checks, exponent=exponent, attempt=attempt,
                       divisor_hex=divisor, pieces=pieces, output_sha256=sha(vector.encode()))
            validate(row, case, expected[ident, method, rot])
            rows.append(row)
        print(f"cold rotation {rot + 1}/{len(ROTATIONS)}", flush=True)
    require(file_identity(table) == identity, f"primorial file changed during measurement: {table}")
    save_rows(CALLS, rows)


def offline():
    crt = read_json("precompute.json")
    build = read_json("broad_image_build.json")
    native = read_json("mapped_prime_generation.json")
    require((crt["table_sha256"], crt["algebra_sha256"], crt["payload_bytes"]) ==
            (build["source_table"], build["algebra_sha"], build["array_bytes"]), "wheel regeneration")
    return dict(wheel=dict(wall_s=crt["total_wall_s"], cpu_s=crt["total_cpu_s"],
                           peak_RSS_bytes=crt["peak_RSS_native_units"], payload_bytes=crt["payload_bytes"],
                           sha256=crt["table_sha256"]),
                primorial=dict(wall_s=native["offline_wall_ns"]/1e9,
                               cpu_s=native["offline_user_s"] + native["offline_system_s"],
                               peak_RSS_bytes=native["offline_process_peak_RSS_bytes"],
                               file_bytes=native["file_bytes"], sha256=native["sha256"]))


def analyze(cases, expected):
    rows = read_rows(CALLS)
    groups = defaultdict(list)
    require(len(rows) == len(expected), "cold row count")
    seen = set()
    for row in rows:
        key = row["id"], row["method"], int(row["rotation"])
        require(key in expected and key not in seen, f"cold key {key}")
        seen.add(key)
        case = cases[row["id"]]
        require(jobs(cases, key[2])[int(row["order"])] == key[:2], f"order {key}")
        validate(row, case, expected[key])
        groups[key[:2]].append(row)
    require(seen == set(expected), "cold case/arm/rotation coverage")
    summary, ratios = [], []
    metrics = ("external_ns", "setup_ns", "internal_ns", "child_cpu_ns", "internal_cpu_ns",
               "stage_ns", "probe_ns", "factor_ns", "a4_ns")
    for family in (*FAMILIES, "equal-family"):
        ids = sorted(ident for ident, c in cases.items() if family == "equal-family" or family == c["family"])
        means = {}
        for method in METHODS:
            records = [r for i in ids for r in groups[i, method]]
            entry = dict(family=family, method=method, inputs=len(ids), processes=len(records))
            for metric in metrics:
                per_id = [statistics.median(int(r[metric]) for r in groups[i, method]) for i in ids]
                raw_mean = statistics.mean(per_id)
                entry[metric.removesuffix("_ns") + "_ms"] = round(raw_mean / 1e6, 6)
                if metric == "external_ns":
                    means[method] = raw_mean, per_id
            entry["peak_rss_MiB"] = round(max(int(r["peak_rss"]) for r in records) / 2**20, 5)
            entry["a4_calls"] = sum(int(r["a4_calls"]) for r in records)
            summary.append(entry)
        for candidate in CANDIDATES:
            for reference in REFERENCES:
                c, per_c = means[candidate]
                b, per_b = means[reference]
                pairs = [x / y for x, y in zip(per_b, per_c, strict=True)]
                ratios.append(dict(family=family, candidate=candidate, reference=reference, inputs=len(ids),
                                   reference_over_candidate=round(b / c, 6),
                                   smallest_per_input_ratio=round(min(pairs), 6),
                                   largest_per_input_ratio=round(max(pairs), 6)))
    costs = offline()
    save_rows(HERE / "cold_summary.tsv", summary)
    save_rows(HERE / "cold_ratios.tsv", ratios)
    report = dict(cases=sorted(cases), measured_processes=len(rows), per_case_processes=len(METHODS)*len(ROTATIONS),
                  a4_calls=sum(int(r["a4_calls"]) for r in rows), distinct_inputs=len(cases),
                  matching_resident_outputs=len(seen), resident_comparators=RESIDENT, offline_precomputation=costs,
                  calls_sha256=file_sha(CALLS), pins_sha256=file_sha(PINS),
                  offline_receipt_sha256={f:file_sha(HERE/f) for f in ("precompute.json","mapped_prime_generation.json")},
                  summary="mean of per-input three-rotation medians; external latency includes process launch to exit",
                  ratio="reference mean / candidate mean; extrema of paired per-input ratios are descriptive")
    (HERE / "cold_audit.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"audited {len(rows)} cold starts, {report['a4_calls']} final A4 decisions", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("select", "run", "analyze"))
    action = parser.parse_args().action
    cases = select_cases()
    if action == "select":
        print("\n".join(sorted(cases)))
        return
    expected = resident_output(cases)
    table, pins = pin_manifest(cases)
    if action == "run":
        freeze(PINS, pins)
        measure(cases, expected, table)
        if not (HERE / "precompute.json").exists():
            print("Cold requests finished; run cold.py analyze once precompute.json is ready.")
            return
    else:
        require(read_json(PINS.name) == pins, "cold input or binary pins changed")
    analyze(cases, expected)


if __name__ == "__main__":
    main()
