"""Offline rank after each polynomial in the frozen two-prime diagnostic.

    python3 -B kmpqs_dependency.py build YAFU_SRC TEMP_BUILD GMP_PREFIX
    python3 -B kmpqs_dependency.py run TEMP_BUILD ../results/cm104-kmpqs-dependencies.tsv

The emitted parity rows use the exact factor-index multiplicities kept by
KMPQS. Its combination indices cancel one repeated large prime. Native
elimination validates the offline nullity at every ordinary solve.
"""
import argparse
import csv
import io
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
import kmpqs_profile as profile


def instrument(source, variant):
    source = profile.instrument(source, variant)
    name = "mpqs" if variant == 1 else "mpqs3"
    source = profile.replace_once(source, f"++qp.attempts; qp.variant = {variant};",
                                  f'gmp_fprintf(stderr, "A %Zx\\n", N); ++qp.attempts; qp.variant = {variant};')
    source = profile.replace_once(source, "qp.survivors += ev;",
                                  'qp.survivors += ev; fprintf(stderr, "P %u %u\\n", qp.polynomials, qp.survivors);')
    mark = f"QP_TIME(QP_REL, {name}_decompose(qs));"
    index = 4 if variant == 1 else 6
    trace = f"""
      unsigned old_full = qs->nrels, old_pair = qs->ncrels;
      {mark}
      for (unsigned row = old_full; row < qs->nrels; ++row) {{
        const uint16_t *p = qs->relations[row] + {index};
        fprintf(stderr, "R");
        for (unsigned j = 1; j <= p[0]; ++j) fprintf(stderr, " %u", p[j]);
        fputc('\\n', stderr);
      }}
      for (unsigned row = old_pair; row < qs->ncrels; ++row) {{
        fprintf(stderr, "R");
"""
    if variant == 1:
        trace += """
        const uint16_t *p = qs->comb_rels[row] + 8;
        unsigned count = (p[0] & 255) + (p[0] >> 8);
        for (unsigned j = 1; j <= count; ++j) fprintf(stderr, " %u", p[j]);
"""
    else:
        trace += """
        for (unsigned h = 0; h < 2; ++h) {
          const uint16_t *p = qs->part_rels[qs->comb_index[2*row + h]] + 6;
          for (unsigned j = 1; j <= p[0]; ++j) fprintf(stderr, " %u", p[j]);
        }
"""
    trace += """        fputc('\\n', stderr);
      }"""
    source = profile.replace_once(source, mark, trace)
    echelon = f"QP_TIME(QP_ECHELON, {name}_rowechelon(qs););"
    return profile.replace_once(source, echelon, echelon + """
  unsigned diagnostic_free = 0;
  for (unsigned j = 0; j < qs->gauss_n; ++j) diagnostic_free += qs->gauss_d[j] < 0;
  fprintf(stderr, "G %u %u\\n", qs->gauss_n, diagnostic_free);""")


def read_rank_trace(lines, known):
    results = {}
    current = None
    for line in lines:
        event, *fields = line.split()
        if event == "A":
            n, = fields
            current = None
            if n in known:
                current = results.setdefault(n, {"native_solves": 0, "attempts": 0})
                current["attempts"] += 1
                # A restart builds different polynomials and a new factor base.
                basis = {}
                columns = nullity = zero = 0
            continue
        if current is None:  # Fixed upstream context warm-ups.
            continue
        if event == "P":
            poly, survivors = map(int, fields)  # counts across all attempts for this n
        elif event == "R":
            v = 0
            for j in fields:
                v ^= 1 << int(j)
            zero += v == 0
            columns += 1
            while v:
                pivot = v.bit_length() - 1
                if pivot not in basis:
                    basis[pivot] = v
                    break
                v ^= basis[pivot]
            else:
                nullity += 1
                if nullity in (1, 3) and f"poly{nullity}" not in current:
                    current[f"poly{nullity}"] = poly
                    current[f"surv{nullity}"] = survivors
                    current[f"attempt{nullity}"] = current["attempts"]
                    current[f"zero{nullity}"] = zero
        elif event == "G":
            native_columns, native_nullity = map(int, fields)
            if (native_columns, native_nullity) != (columns, nullity) or columns - len(basis) != nullity:
                raise ValueError(f"native elimination mismatch on {n}")
            current.update(native_solves=current["native_solves"] + 1,
                           final_columns=columns, final_nullity=nullity, final_zero=zero)
        else:
            raise ValueError(f"unexpected event {event}")
    return results


def run(build, output):
    inputs = profile.corpus()
    baseline = {r["n_hex"]: r for r in profile.records(profile.RESULTS / "cm104-kmpqs-phases.tsv")}
    completed = subprocess.run([str(build.resolve() / "qs-profile")], text=True, capture_output=True,
                               input="".join(r["n_hex"] + "\n" for r in inputs), check=True)
    counts = read_rank_trace(completed.stderr.splitlines(), baseline)
    plain = list(csv.DictReader(io.StringIO(completed.stdout), delimiter="\t"))
    if len(counts) != len(inputs) or len(plain) != len(inputs):
        raise ValueError("missing inputs")
    rows = []
    for inp, observed in zip(inputs, plain):
        n = inp["n_hex"]
        ref, rank = baseline[n], counts[n]
        if (n != observed["n_hex"] or observed["factors_hex"] != ref["factors_hex"] or
                any(observed[k] != ref[k] for k in ("attempts", "polynomials", "scan_survivors",
                    "final_calls", "last_full", "last_combined", "last_partial")) or
                rank["native_solves"] != int(ref["final_calls"]) or
                rank["attempts"] != int(ref["attempts"]) or
                rank["final_columns"] != int(ref["last_full"]) + int(ref["last_combined"])):
            raise ValueError(f"baseline mismatch on {n}")
        row = {k: ref[k] for k in ("seed", "input_id", "n_hex", "bits", "kmpqs_variant",
                                   "polynomials", "scan_survivors")}
        row.update(rank)
        rows.append(row)
    with output.open("w") as f:
        print(f"# YAFU={profile.PIN} exact GF(2) column rank at polynomial boundaries; counts only", file=f)
        print("# poly1/poly3 and surv1/surv3 are cumulative including previous attempts, while rank restarts per attempt.", file=f)
        print("# zero1/zero3 counts singleton zero columns up to the threshold in its attempt. A dependency may yield a trivial gcd.", file=f)
        fields = ["seed", "input_id", "n_hex", "bits", "kmpqs_variant", "attempts", "polynomials", "scan_survivors",
                  "attempt1", "poly1", "surv1", "zero1", "attempt3", "poly3", "surv3", "zero3",
                  "native_solves", "final_columns", "final_nullity", "final_zero"]
        writer = csv.DictWriter(f, fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for v in ("1", "3", "all"):
        subset = [r for r in rows if v == "all" or r["kmpqs_variant"] == v]
        for t in (1, 3):
            npoly = sum(int(r[f"poly{t}"]) for r in subset) / sum(int(r["polynomials"]) for r in subset)
            nsurv = sum(int(r[f"surv{t}"]) for r in subset) / sum(int(r["scan_survivors"]) for r in subset)
            # Work proxy only: retain each input's setup, scale later phases
            # by counts, and grant all checking, solving and reconstruction free.
            projected = 0
            total = 0
            for r in subset:
                b = baseline[r["n_hex"]]
                projected += sum(int(b[k]) for k in ("setup_ns", "factor_base_ns", "poly_setup_ns"))
                poly_ns = sum(int(b[k]) for k in ("next_poly_ns", "sieve_ns", "scan_ns"))
                projected += poly_ns * int(r[f"poly{t}"]) / int(r["polynomials"])
                projected += int(b["relation_ns"]) * int(r[f"surv{t}"]) / int(r["scan_survivors"])
                total += int(b["total_ns"])
            print(f"{v} nullity {t}: polynomials {npoly:.4f}, survivors {nsurv:.4f} "
                  f"of baseline; optimistic phase/count speed proxy {total / projected:.4f}")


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
        profile.build(args.yafu, args.directory, args.gmp, instrument)
    else:
        run(args.directory, args.output)
