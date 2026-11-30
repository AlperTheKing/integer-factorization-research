"""Grant complete rational norm factorizations to a fixed finite quadratic pencil."""
import argparse
import csv
from hashlib import sha256
from math import gcd, isqrt
from pathlib import Path
import sys

from pencil import Kernel, POINTS, basis, support

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lp104"))
from graph import certified_residuals


def run_case(case, n, stride, helper):
    m, f, g = basis(n)
    fields = {"g": g}
    for j in range(-3, 4):
        fields[f"t{j}"] = tuple(x + j * stride * y for x, y in zip(f, g, strict=True))
    # The implicit edge numbering below requires exactly eight admitted sides on every point.
    # A nonunit is a meaningful output of the finite sieve and must be reported separately.
    for C, B, A in fields.values():
        d = B*B-4*A*C
        if not A or (d >= 0 and isqrt(d)**2 == d):
            raise ValueError((case, "reducible or linear polynomial"))
        if gcd(2*A*d, n) != 1 or (A*m*m+B*m+C) % n:
            raise ValueError((case, "nonunit field or invalid modular root", gcd(2*A*d,n)))
    values = [tuple(A*a*a + B*a*b + C*b*b for C,B,A in fields.values()) for a,b in POINTS]
    pool = {abs(z) for row in values for z in row} | {abs(A) for _,_,A in fields.values()}
    if any(gcd(a-b*m,n) != 1 for a,b in POINTS) or any(gcd(z,n) != 1 for z in pool):
        raise ValueError((case, "nonunit site or norm"))
    factors = certified_residuals(pool, helper)
    # Device-independent digest of every exact absolute-integer factorization (including the unit).
    digest = sha256()
    parity = {}
    for v in sorted(pool):
        digest.update(f"{v} ".encode())
        digest.update((" ".join(f"{p}^{e}" for p,e in factors[v])+"\n").encode())
        parity[v] = frozenset(p for p,e in factors[v] if e%2)
    mat, original = Kernel(), Kernel()
    for row in values:
        norms = {}
        for (side, (_,_,A)), F in zip(fields.items(),row,strict=True):
            norm = parity[abs(A)] ^ parity[abs(F)]
            norms[side] = norm | {-1} if (F < 0) != (A < 0) else norm
        for side in list(fields)[1:]:
            mat.insert("g",norms["g"],side,norms[side])
        original.insert("g",norms["g"],"t0",norms["t0"])
    assert mat.count == 7*len(POINTS) and len(mat.basis)+len(mat.deps) == mat.count
    return mat,original,len(pool),max(pool),digest.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("public_manifest",type=Path)
    ap.add_argument("factor_helper",type=Path)
    ap.add_argument("outdir",type=Path)
    ap.add_argument("--stride", type=int, choices=(1,6,30), default=1)
    ap.add_argument("--limit", type=int, choices=range(1,13), default=12)
    ap.add_argument("--replication", action="store_true", help="frozen width-stratified second-seed panel at stride one")
    args = ap.parse_args()
    with args.public_manifest.open() as src:
        manifest = list(csv.DictReader(src,delimiter="\t"))
    if args.replication:
        if args.stride != 1 or args.limit != 12:
            ap.error("replication uses twelve inputs and stride one")
        widths = (72,75,78,81,84,87,90,93,96,99,102,104)
        inputs = [min((r for r in manifest if r["seed"] == "106019" and int(r["bits"]) == b),
                      key=lambda r: int(r["id"])) for b in widths]
    else:
        inputs = manifest[:args.limit]
    if len({r["n_hex"] for r in inputs}) != args.limit:
        raise ValueError("incomplete or duplicate panel")
    prefix = "replication" if args.replication else f"oracle-{args.stride}"
    result_file = args.outdir/("replication.tsv" if args.replication else f"{prefix}-summary.tsv")
    history_file = args.outdir/f"{prefix}-kernels.tsv"
    has_dependency = False
    with result_file.open("w") as out, history_file.open("w") as deps:
        summary = csv.writer(out,delimiter="\t",lineterminator="\n")
        kernel = csv.writer(deps,delimiter="\t",lineterminator="\n")
        summary.writerow("case seed id bits n stride points distinct_abs_ints max_abs_int factor_digest columns star_rows star_rank star_nullity pair_rows pair_rank pair_nullity".split())
        kernel.writerow("case stride B policy dependency edges".split())
        for case,record in enumerate(inputs):
            n = int(record["n_hex"],16)
            mat,pair,unique,maximum,digest = run_case(case,n,args.stride,args.factor_helper)
            summary.writerow([case,record["seed"],record["id"],record["bits"],n,args.stride,len(POINTS),unique,maximum,digest,len(mat.indices),mat.count,
                              len(mat.basis),len(mat.deps),pair.count,len(pair.basis),len(pair.deps)])
            for idx,mask in enumerate(mat.deps):
                has_dependency = True
                kernel.writerow([case,args.stride,"all","unrestricted",idx,",".join(map(str,support(mask)))])
            out.flush()
            deps.flush()
    if not has_dependency:
        history_file.unlink()


if __name__ == "__main__":
    main()
