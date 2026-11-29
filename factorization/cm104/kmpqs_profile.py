"""Build and run an instrumented private copy of the pinned scalar KMPQS.

    python3 kmpqs_profile.py build /path/to/yafu /tmp/qs-profile /path/to/gmp/prefix
    python3 kmpqs_profile.py run /tmp/qs-profile ../results/cm104-kmpqs-phases.tsv
"""
import argparse
import csv
import io
import math
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
PIN = "aa04cda61605377f0bc1ea12c167d45aa9ebe0d0"
HASHES = {104281: "b29b6847f0a14710", 104287: "e0531ce49f7baa7c", 104311: "10542f243ab66bbc"}
PHASES = ("setup", "factor_base", "poly_setup", "next_poly", "sieve", "scan",
          "relation", "matrix_init", "final_excl_echelon", "echelon")


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"upstream instrumentation anchor is ambiguous or absent: {old}")
    return source.replace(old, new)


def instrument(source, variant):
    fun = "mpqs" if variant == 1 else "mpqs3"
    tag = f"static int {fun}_factor0("
    begin = source.index(tag)
    end = source.index(f"void *kmpqs{variant}_ctx_new(", begin)
    body = source[begin:end]
    final_args = "qs" if variant == 1 else "qs, max_bits"
    changes = [
        (f"{fun}_choose_multiplier(qs);\n  {fun}_choose_parameter(qs, retry);",
         f"++qp.attempts; qp.variant = {variant};\n"
         f"  QP_TIME(QP_SETUP, {fun}_choose_multiplier(qs); {fun}_choose_parameter(qs, retry));"
         "\n  qp.fb = qs->nFB; qp.length = qs->sievelen;"),
        (f"{fun}_generate_FB(qs);", f"QP_TIME(QP_FB, {fun}_generate_FB(qs));"),
        (f"if ((err={fun}_SI_init(qs))<1)", f"QP_TIME(QP_SI, err={fun}_SI_init(qs)); if (err<1)"),
        (f"if (!{fun}_next_pol(qs))", f"QP_TIME(QP_POLY, err={fun}_next_pol(qs)); if (!err)"),
        (f"{fun}_sieve(qs);", f"QP_TIME(QP_SIEVE, {fun}_sieve(qs)); ++qp.polynomials;"),
        (f"ev={fun}_evaluate(qs);", f"QP_TIME(QP_SCAN, ev={fun}_evaluate(qs)); qp.survivors += ev;"),
        (f"{fun}_decompose(qs);", f"QP_TIME(QP_REL, {fun}_decompose(qs));\n"
         "      qp.full = qs->nrels; qp.partial = qs->nprels; qp.combined = qs->ncrels;"),
        (f"if ({fun}_matrix_init(qs))", f"QP_TIME(QP_MATRIX, err={fun}_matrix_init(qs)); if (err)"),
        (f"if ({fun}_final({final_args}))", f"++qp.final_calls; QP_TIME(QP_FINAL, err={fun}_final({final_args})); if (err)"),
    ]
    for old, new in changes:
        body = replace_once(body, old, new)
    source = source[:begin] + body + source[end:]
    echelon = f"{fun}_rowechelon(qs);"
    return '#include "kmpqs_profile.h"\n' + replace_once(source, echelon, f"QP_TIME(QP_ECHELON, {echelon});")


def build(src, out, gmp, instrumenter=instrument):
    src, out, gmp = (x.resolve() for x in (src, out, gmp))
    if out == src or src in out.parents:
        raise ValueError("select a build directory outside the upstream checkout")
    git = ["git", "-C", str(src)]
    head = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
    if head != PIN:
        raise ValueError(f"expected YAFU at {PIN}")
    subprocess.run(git + ["diff", "--quiet", PIN], check=True)
    out.mkdir(parents=True, exist_ok=True)
    upstream = src / "factor/kmpqs"
    includes = [HERE, upstream, src / "arith/limb", src / "ytools", src / "include", gmp / "include"]
    cc = [os.environ.get("CC", "cc"), "-std=gnu11", "-O3", "-DNDEBUG", "-DKMPQS_NO_SIMD"]
    cc.extend("-I" + str(path) for path in includes)
    sources = [upstream / "kmpqs.c", src / "top/aprcl/tinyprp.c",
               src / "arith/limb/limb2.c", src / "ytools/ytools.c", HERE / "kmpqs_profile.c"]
    for v in (1, 3):
        name = f"kmpqs{v}.c"
        local = out / name
        local.write_text(instrumenter((upstream / name).read_text(), v))
        sources.append(local)
    subprocess.run(cc + [str(p) for p in sources] + ["-L" + str(gmp / "lib"), "-lgmp", "-lm",
                   "-o", str(out / "qs-profile")], check=True)


def records(path):
    with path.open() as f:
        yield from csv.DictReader((s for s in f if not s.startswith("#")), delimiter="\t")


def corpus():
    inputs = [r for r in records(RESULTS / "cm104-isogeny.tsv")
              if r["panel"] == "two-prime" and r["method_id"] == "0"]
    if len(inputs) != 384 or {int(r["seed"]) for r in inputs} != set(HASHES):
        raise ValueError("unexpected two-prime panel")
    for seed, expected in HASHES.items():
        rows = [r for r in inputs if int(r["seed"]) == seed]
        if [int(r["input_id"]) for r in rows] != list(range(128)):
            raise ValueError("unexpected seed or input order")
        digest = 14695981039346656037
        for r in rows:
            for b in int(r["n_hex"], 16).to_bytes(16, "little"):
                digest = (digest ^ b) * 1099511628211 % 2**64
        if f"{digest:016x}" != expected:
            raise ValueError("input digest mismatch")
    return inputs


def run(directory, output):
    inputs = corpus()
    expected = {}
    for r in records(RESULTS / "cm104-isogeny-probe.tsv"):
        if r["method_id"] != "8":
            continue
        pairs = [s.split("^") for s in r["prime_factors_hex_pow_decimal"].split(",")]
        expected[r["n_hex"]] = sorted(int(p, 16) for p, e in pairs for _ in range(int(e)))
    raw = subprocess.check_output([str(directory.resolve() / "qs-profile")],
                                  input="".join(r["n_hex"] + "\n" for r in inputs), text=True)
    reader = csv.DictReader(io.StringIO(raw), delimiter="\t")
    rows = list(reader)
    if len(rows) != len(inputs):
        raise ValueError("missing measured calls")
    for r, checked in zip(rows, inputs):
        n = int(r["n_hex"], 16)
        factors = sorted(int(p, 16) for p in r["factors_hex"].split(","))
        if (r["n_hex"] != checked["n_hex"] or r["bits"] != checked["bits"] or
                len(factors) != 2 or not all(1 < p < n for p in factors) or
                factors != expected[r["n_hex"]] or math.prod(factors) != n):
            raise ValueError("full certified factorization mismatch")
        variant = 1 if n.bit_length() <= 96 else 3
        if int(r["kmpqs_variant"]) != variant or sum(int(r[p + "_ns"]) for p in PHASES) > int(r["total_ns"]):
            raise ValueError("invalid variant or overlapping phases")
        r.update(seed=checked["seed"], input_id=checked["input_id"])
    with output.open("w") as f:
        print(f"# YAFU={PIN} scalar; one instrumented dispatch per certified two-prime input; contexts warmed first", file=f)
        print("# Phases are disjoint wall-clock ns; instrumentation overhead retained. Last counters describe final attempt.", file=f)
        w = csv.DictWriter(f, ["seed", "input_id", *reader.fieldnames], delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for v in ("1", "3"):
        subset = [r for r in rows if r["kmpqs_variant"] == v]
        total = sum(int(r["total_ns"]) for r in subset)
        print(f"KMPQS{v}: {len(subset)} certified inputs, {total / 1e6:.3f} ms summed")
        print(" ".join(f"{p}={100 * sum(int(r[p + '_ns']) for r in subset) / total:.2f}%"
                       for p in PHASES))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    for arg in ("yafu", "directory", "gmp"):
        b.add_argument(arg, type=Path)
    r = sub.add_parser("run")
    r.add_argument("directory", type=Path)
    r.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.cmd == "build":
        build(args.yafu, args.directory, args.gmp)
    else:
        run(args.directory, args.output)
