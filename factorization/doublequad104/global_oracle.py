"""Check the signed projective targets using finite ray classes and exact ideal witnesses."""
import argparse
import csv
import json
from math import gcd, isqrt
from pathlib import Path
import subprocess
import sys

from gap_audit import gap_divisors

HERE = Path(__file__).resolve().parent


def odd_coefficients(p, q):
    """Each odd coefficient occurs twice in the ordered target set after swapping A,C."""
    out = []
    for h in gap_divisors(q-p):
        if h % 2 == 0:
            continue
        a = h if h % 4 == 1 else -h
        if a > 0 and isqrt(a)**2 == a:
            continue
        if pow(a, (p-1)//2, p) == pow(a, (q-1)//2, q) == 1:
            c = (q-p)**2 // a
            assert c % 2 == 0 and gcd(a, 2*(p+q), c) == 1
            out.append(a)
    return sorted(out, key=abs)


def run_gp(gp, script, timeout, with_basis=False):
    # Avoid expanding huge fundamental units. Each child has an independent time budget.
    preamble = "default(nbthreads,1);\ndefault(parisizemax,268435456);\n"
    proc = subprocess.run([gp, "-qf", "-s", "48M"], input=preamble+script+"\nquit;\n",
                          cwd=HERE, text=True, capture_output=True, timeout=timeout)
    marked = [line for line in proc.stdout.splitlines() if line.startswith("DONE\t")]
    if proc.returncode or len(marked) != 1:
        raise RuntimeError(proc.stderr[-1200:] or proc.stdout[-1200:])
    result = list(map(int, marked[0].split("\t")[1:]))
    if not with_basis:
        return result
    basis, = [line for line in proc.stdout.splitlines() if line.startswith("BASIS\t")]
    return result, [json.dumps(json.loads(s), separators=(",", ":"))
                    for s in basis.split("\t")[1:]]


def self_test(gp, timeout):
    # Both signs, plus a locally admissible form which fails over the integers.
    for p, q, a, expected in ((3, 29, 13, 1), (7, 13, -3, 1), (3, 47, -11, 0)):
        c = (p-q)**2 // a
        direct = f'print("DONE\\t", #qfbsolve(Qfb({a},{2*(p+q)},{c}),1)>0);'
        if run_gp(gp, direct, timeout) != [expected]:
            raise ValueError("unexpected exact direct result")
        script = f'read("global_oracle.gp");\nglobaloracle({p},{q},[{a}],1);'
        result = run_gp(gp, script, timeout)
        if result[-2:] != [expected, 1-expected]:
            raise ValueError("ray result disagrees with exact indefinite-form solver")
    # The first modified witness has the wrong ideal. The second has the
    # correct ideal but fails the finite congruence modulo four.
    negative = ('read("global_oracle.gp");\n'
                'nf=nfinit(x^2-85); id=idealhnf(nf,1); bid=idealstar(nf,4,2);\n'
                'rejected(t)=iferr(verifygenerator(nf,bid,id,Mat([t,1]));0,E,1);\n'
                'print("DONE\\t",rejected(2),"\\t",rejected(-1));')
    if run_gp(gp, negative, timeout) != [1, 1]:
        raise ValueError("accepted a modified compact witness")
    print("Three fully certified toy forms matched qfbsolve. Two modified witnesses were rejected.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, nargs="?")
    parser.add_argument("--gp", default="gp")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--timeout", type=int, default=45, help="seconds per field")
    parser.add_argument("--certify", type=int, default=0,
                        help="additional seconds per field for full, unconditional bnfcertify")
    args = parser.parse_args()
    if args.timeout <= 0 or args.certify < 0:
        parser.error("invalid time budget")
    if args.self_test:
        self_test(args.gp, args.timeout)
        return
    if not args.manifest:
        parser.error("provide the certified manifest or --self-test")
    with args.manifest.open() as f:
        labels = {r["n_hex"]: r for r in csv.DictReader(f, delimiter="\t")}
    with (HERE / "projective-counts.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("seed id bits n local_targets conductor provisional_class_number "
                    "provisional_ray_order odd_primes witness_index witness_factors "
                    "proven_yes proven_no nonzero_ray_unverified untested certification "
                    "prime_order witness_lattice_rows".split())
    for row in rows:
        n, total = int(row["n"]), int(row["local_total"])
        label = labels[format(n,"x")]
        p, q = (int(label[key], 16) for key in ("p_hex","q_hex"))
        coefficients = odd_coefficients(p, q)
        assert p*q == n and 2*len(coefficients) == total
        prefix = (row["seed"], row["id"], row["bits"], n, total)
        def script(certify):
            return f'read("global_oracle.gp");\nglobaloracle({p},{q},{coefficients},{certify});'
        try:
            result, basis = run_gp(args.gp, script(0), args.timeout, with_basis=True)
            f, h, ray, primes, index, factors, yes, pending = result
        except subprocess.TimeoutExpired:
            writer.writerow((*prefix,*["-"]*6,0,0,0,total,"timeout","-","-"))
            sys.stdout.flush()
            continue
        assert yes+pending == len(coefficients)
        certified = 0
        status = "unattempted"
        if args.certify and pending:
            try:
                confirmed = run_gp(args.gp, script(1), args.certify)
                if confirmed[-2:] != [yes, pending]:
                    raise ValueError("certified and preliminary counts differ")
                certified, status = 1, "complete"
            except subprocess.TimeoutExpired:
                status = "timeout"
        writer.writerow((*prefix,f,h,ray,primes,index,factors,2*yes,
                         2*pending if certified else 0, 0 if certified else 2*pending, 0, status, *basis))
        sys.stdout.flush()


if __name__ == "__main__":
    main()
