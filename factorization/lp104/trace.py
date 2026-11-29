"""Trace every survivor of the pinned scalar KMPQS, verify exact accepted rows.

build YAFU_CHECKOUT BUILD_DIRECTORY GMP_PREFIX
run BUILD_DIRECTORY MANIFEST TRACE EVIDENCE [--seed SEED]

The trace is an untimed artifact. Each R record includes a nonnegative left
square root in hex, the signed decimal value y*y-k*N including the factor A,
and a bit recording actual retention by KMPQS. Polynomial numbering restarts
with each B. P includes the exact number of candidates on its polynomial.
"""
import argparse
import csv
import gzip
import io
from itertools import chain
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cm104"))
import kmpqs_profile as profile


def instrument(source, variant):
    source = profile.instrument(source, variant)
    name = "mpqs" if variant == 1 else "mpqs3"
    rep = profile.replace_once
    start = f"++qp.attempts; qp.variant = {variant};"
    source = rep(source, start, 'gmp_fprintf(stderr, "A\\t%Zx\\n", N);\n  ' + start)
    # At this point polynomial setup has removed the A pool from the ordinary
    # base and populated the distinct multiplier and A arrays.
    anchor = f"while (1) {{\n    QP_TIME(QP_POLY, err={name}_next_pol(qs));"
    record_base = r'''
    fprintf(stderr, "F\t");
    for (unsigned j=0; j<qs->nFB; ++j)
      fprintf(stderr, "%s%u", j ? "," : "", qs->FB[2*j]);
    for (unsigned j=0; j<qs->nAdiv_total; ++j)
      fprintf(stderr, ",%u", qs->Adiv_all[j]);
    for (unsigned j=0; j<qs->nFBk; ++j)
      fprintf(stderr, ",%u", qs->FBk[j]);
    fputc('\n', stderr);
'''
    source = rep(source, anchor, record_base + anchor)
    # Both signed coefficients fit 64 bits on this finite domain. Rebuild A
    # from its active prime factors before exporting exact polynomial metadata.
    a = "qs->A" if variant == 1 else "qs->A_64"
    b = "qs->B" if variant == 1 else "qs->B_64"
    c = "qs->C" if variant == 1 else "qs->C_64"
    guard = ("if (fabs(qs->B_dbl) >= 0x1p62 || qs->A_dbl >= 0x1p62) abort();"
             if variant == 3 else "")
    pol = r'''
    {
      GUARD
      uint64_t product = 1;
      for (unsigned j=0; j<qs->nAdiv_total; ++j)
        if (qs->Adiv_active[j] && __builtin_mul_overflow(product, qs->Adiv_all[j], &product)) abort();
      if (product != (uint64_t)AVAL) abort();
      fprintf(stderr, "P\t%u\t%llu\t%lld\t%u\t%llu\n",ev,(unsigned long long)product,
              (long long)BVAL, (unsigned)qs->multiplier, (unsigned long long)CVAL);
    }'''
    pol = pol.replace("GUARD", guard).replace("AVAL",a).replace("BVAL",b).replace("CVAL",c)
    source = rep(source, "qp.survivors += ev;", "qp.survivors += ev;" + pol)
    # Observe all pre-hash absolute roots. For the 96-bit representation use
    # its original conversion of (high approximate bits, exact low 64 bits).
    if variant == 1:
        anchor = "if (mpqs_hash_rel(qs, axb)) goto next;"
        get_y = "mpz_set_ui(trace_y, (unsigned long)axb);"
        offset = 4
    else:
        anchor = "if (mpqs3_hash_rel(qs, (uint32_t)axb_64)) goto next;"
        get_y = """
        uint32_t trace_words[3];
        mpqs3_convert(trace_words, axb_dbl, axb_64);
        mpz_set_v(trace_y, trace_words);"""
        offset = 6
    source = rep(source, anchor, """
    unsigned trace_full = qs->nrels, trace_single = qs->nprels, trace_pair = qs->ncrels;
    int trace_x = x;
    mpz_t trace_y, trace_rhs, trace_fact;
    mpz_inits(trace_y, trace_rhs, trace_fact, NULL);
    """ + get_y + "\n    " + anchor)
    # All exits from an individual survivor converge here, including duplicate
    # rejections. Assert exact agreement with the signed factors stored in rels.
    begin = source.index(f"static void {name}_decompose(")
    end = source.index(f"static int {name}_matrix_init(", begin)
    text = source[begin:end]
    witness = r'''
    {
      unsigned used = (trace_full != qs->nrels || trace_single != qs->nprels || trace_pair != qs->ncrels);
      mpz_mul(trace_rhs, trace_y, trace_y);
      mpz_sub(trace_rhs, trace_rhs, qs->kN);
      if (used) {
        mpz_set_ui(trace_fact, ulqx);
        const uint16_t *entries = rels[i] + OFFSET;
        for (unsigned j=1; j<=entries[0]; ++j) {
          unsigned index = entries[j], p;
          if (!index) { mpz_neg(trace_fact, trace_fact); continue; }
          if (index <= qs->nFBk) p=qs->FBk[index-1];
          else if (index <= qs->nFBk + qs->nFB) p=qs->FB[2*(index-qs->nFBk-1)];
          else {
            unsigned a=index-qs->nFBk-qs->nFB-1;
            if (a >= qs->nAdiv_total) abort();
            p=qs->Adiv_all[a];
          }
          mpz_mul_ui(trace_fact, trace_fact, p);
        }
        if (mpz_cmp(trace_rhs, trace_fact)) {
          gmp_fprintf(stderr, "inconsistent candidate %Zx expected %Zd stored %Zd\n",
                      trace_y, trace_rhs, trace_fact);
          abort();
        }
      }
      gmp_fprintf(stderr, "R\t%Zx\t%Zd\t%u\t%d\n", trace_y, trace_rhs, used, trace_x);
      mpz_clears(trace_y, trace_rhs, trace_fact, NULL);
    }'''.replace("OFFSET", str(offset))
    source = source[:begin] + rep(text, "next: ;", "next: " + witness) + source[end:]
    e = f"QP_TIME(QP_ECHELON, {name}_rowechelon(qs););"
    return rep(source, e, e + r'''
    unsigned trace_free = 0;
    for (unsigned j=0; j<qs->gauss_n; ++j) trace_free += qs->gauss_d[j] < 0;
    fprintf(stderr, "G\t%u\t%u\n", trace_free, qs->gauss_n);
''')


def normalized(raw, known, output):
    current = None
    results = {}
    attempt = poly = remaining = 0
    for line in chain(io.StringIO(raw), ["A\tend"]):
        line = line.rstrip("\n")
        tag, *fields = line.split("\t")
        if tag == "A":
            if remaining:
                raise ValueError("missing final survivor")
            n, = fields
            if current is not None:
                print("E", attempt, sep="\t", file=output)
                if n != current:
                    print("Z", file=output)
            if n not in known:
                current = None
                continue
            if n != current:
                if n in results:
                    raise ValueError("noncontiguous input")
                results[n] = dict(polynomials=0, survivors=0, stored=0, solves=0)
                attempt = 0
                print("I", n, sep="\t", file=output)
            current = n
            attempt += 1
            poly = 0
            stats = results[n]
            stats["attempts"] = attempt
            print("B", attempt, sep="\t", file=output)
            continue
        if current is None:
            continue
        if tag == "F":
            base = [int(v) for v in fields[0].split(",")]
            if len(base) != len(set(base)) or min(base) != 2:
                raise ValueError("invalid factor base")
        elif tag == "P":
            if remaining:
                raise ValueError("missing survivors")
            remaining, a, b, multiplier, c_low = map(int, fields)
            c, rem = divmod(b*b-multiplier*int(current,16), a)
            if rem or c % 2**64 != c_low:
                raise ValueError("inconsistent polynomial coefficients")
            poly += 1
            stats["polynomials"] += 1
            fields = [str(poly), str(remaining)]
        elif tag == "R":
            y, signed, used = int(fields[0], 16), int(fields[1]), int(fields[2])
            x = int(fields[3])
            if (remaining <= 0 or used not in (0, 1) or signed == 0 or y != abs(a*x+b) or
                    signed != a*(a*x*x+2*b*x+c)):
                raise ValueError("invalid native row")
            fields = fields[:3]
            remaining -= 1
            stats["survivors"] += 1
            stats["stored"] += used
        elif tag == "G":
            if remaining or len(fields) != 2:
                raise ValueError("incomplete polynomial at matrix solve")
            stats["solves"] += 1
        else:
            raise ValueError(f"unrecognized native event {tag}")
        print(tag, *fields, sep="\t", file=output)
    if set(results) != set(known):
        raise ValueError("missing native inputs")
    return results


def run(args):
    cases = [r for r in profile.records(args.manifest)
             if args.seed is None or int(r["seed"]) == args.seed]
    ns = [r["n_hex"] for r in cases]
    if not ns or len(set(ns)) != len(ns):
        raise ValueError("missing or duplicate manifest inputs")
    for r in cases:
        if int(r["p_hex"],16)*int(r["q_hex"],16) != int(r["n_hex"],16):
            raise ValueError("invalid manifest product")
    proc = subprocess.run([str(args.directory.resolve() / "qs-profile")],
                          input="".join(n+"\n" for n in ns), text=True, capture_output=True)
    if proc.returncode:
        raise RuntimeError(f"native trace failed {proc.returncode}: {proc.stderr[-800:]}")
    native = list(csv.DictReader(io.StringIO(proc.stdout), delimiter="\t"))
    if [r["n_hex"] for r in native] != ns:
        raise ValueError("missing results or reordered native inputs")
    with (gzip.open(args.trace,"wt") if args.trace.suffix == ".gz" else args.trace.open("w")) as dst:
        stats = normalized(proc.stderr, set(ns), dst)
    with args.evidence.open("w") as dst:
        print(f"# Scalar KMPQS {profile.PIN}. Every stored row reconstructed with its signed small factors, A, and residual.", file=dst)
        print("# Every survivor checked against |A*x+B| and A*(A*x^2+2*B*x+C) with C=(B^2-k*N)/A. Untimed counts. Only output checking uses the input's factors.", file=dst)
        fields = ("seed","id","n_hex","bits","variant","attempts","polynomials","survivors","stored","solves","final_full","final_partial","final_pair")
        writer = csv.DictWriter(dst, fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for case, obs in zip(cases,native,strict=True):
            n = case["n_hex"]
            s = stats[n]
            if (any(int(obs[key]) != s[key2] for key,key2 in
                    [("attempts","attempts"),("polynomials","polynomials"),("scan_survivors","survivors"),("final_calls","solves")]) or
                    sorted(int(x,16) for x in obs["factors_hex"].split(",")) != sorted((int(case["p_hex"],16),int(case["q_hex"],16)))):
                raise ValueError(f"stock output mismatch at {n}")
            writer.writerow(dict(seed=case["seed"],id=case["id"],n_hex=n,bits=case["bits"],
                                 variant=obs["kmpqs_variant"], **s, final_full=obs["last_full"],
                                 final_partial=obs["last_partial"],final_pair=obs["last_combined"]))
    print(f"{len(cases)} complete stock factorizations, {sum(s['polynomials'] for s in stats.values())} polynomials, {sum(s['survivors'] for s in stats.values())} scanned survivors.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="cmd",required=True)
    b = s.add_parser("build")
    for key in ("yafu","directory","gmp"): b.add_argument(key,type=Path)
    r = s.add_parser("run")
    for key in ("directory","manifest","trace","evidence"): r.add_argument(key,type=Path)
    r.add_argument("--seed", type=int)
    args = p.parse_args()
    if args.cmd == "build":
        profile.build(args.yafu,args.directory,args.gmp,instrument)
    else:
        run(args)
