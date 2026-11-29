"""Offline three-bit threshold on unchanged native polynomial and sieve streams.

build YAFU_CHECKOUT BUILD_DIRECTORY GMP_PREFIX
run BUILD_DIRECTORY MANIFEST STOCK_TRACE EXPANDED_TRACE EVIDENCE
"""
import argparse
import csv
import io
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from trace import instrument as base_instrument, normalized, profile


def instrument(source, variant):
    source = base_instrument(source, variant)
    name = "mpqs" if variant == 1 else "mpqs3"
    spot = f"QP_TIME(QP_SCAN, ev={name}_evaluate(qs));"
    scan = r'''
    {
      /* Read every final byte before the destructive native scan. Interpret
         3 bits of residual size in precisely this attempt's log units. */
      double scale = qs->logbound / (log(qs->maxval_dbl) - qs->accept*log(2.0));
      int threshold = 128 - (int)floor(0.5 + scale*log(8.0));
      if (threshold <= 0 || threshold >= 128) abort();
      fprintf(stderr,"L\t%d\t%u",threshold,qs->sievelen);
      for (unsigned index=0; index<qs->sievelen; ++index) {
        unsigned score = qs->sievearray[index];
        if (score >= (unsigned)threshold)
          fprintf(stderr, "\t%d:%u", (int)index-(int)qs->disp, score);
      }
      fputc('\n', stderr);
    }
'''
    return profile.replace_once(source,spot,scan + spot)


def read_stock(path, cases):
    buf = io.StringIO()
    emit = False
    with path.open() as f:
        for line in f:
            if line.startswith("I\t"):
                emit = line.rstrip("\n").split("\t")[1] in cases
            if emit:
                buf.write(line)
    return buf.getvalue()


def expanded(raw, cases):
    """Verify unchanged native scan as a prefix of all high-bit candidates.

    Transform each complete polynomial to the original trace schema, with
    additional survivors in ascending sieve position and stock acceptance 0.
    """
    out = io.StringIO()
    stock_out = io.StringIO()
    lines = iter(raw.splitlines())
    per = {n: dict(sieve_positions=0, native=0, expanded=0, extra_native_high=0,
                   min_cut=128, max_cut=0) for n in cases}
    current = None
    for line in lines:
        parts = line.split("\t")
        if parts[0] == "A":
            current = parts[1]
        if parts[0] != "L":
            print(line,file=out)
            print(line,file=stock_out)
            continue
        thresh, length = map(int,parts[1:3])
        xs = [tuple(map(int, s.split(":"))) for s in parts[3:]]
        if not 0 < thresh < 128 or any(not thresh <= sc <= 255 for x,sc in xs):
            raise ValueError("bad expanded score")
        if any(x2 <= x1 for (x1,_),(x2,_) in zip(xs,xs[1:])):
            raise ValueError("expanded positions not strictly increasing")
        p = next(lines).split("\t")
        if p[0] != "P" or len(p) != 6:
            raise ValueError("missing polynomial")
        count,a,b,m,c_low = map(int,p[1:])
        yn = m*int(current,16)
        c, rem = divmod(b*b-yn,a)
        if rem or c % 2**64 != c_low:
            raise ValueError("inconsistent C")
        original = {}
        print(*p,sep="\t",file=stock_out)
        for _ in range(count):
            r = next(lines).split("\t")
            if r[0] != "R":
                raise ValueError("missing native survivor")
            x = int(r[4])
            if x in original:
                raise ValueError("duplicate stock position")
            original[x] = r
            print(*r,sep="\t",file=stock_out)
        high = [x for x,sc in xs if sc >= 128]
        if list(original) != high[:count]:
            raise ValueError("stock list is not the actual high-bit prefix")
        print("P",len(xs),*p[2:],sep="\t",file=out)
        for x,_ in xs:
            y = abs(a*x+b)
            value = a*(a*x*x+2*b*x+c)
            if y*y-value != yn or value == 0:
                raise ValueError("invalid expanded candidate")
            if x in original:
                row = original[x]
                if int(row[1],16) != y or int(row[2]) != value:
                    raise ValueError("candidate differs from native row")
            else:
                row = ["R",f"{y:x}",value,0,x]
            print(*row,sep="\t",file=out)
        if current in cases:
            stats = per[current]
            stats["min_cut"] = min(stats["min_cut"],thresh)
            stats["max_cut"] = max(stats["max_cut"],thresh)
            stats["native"] += count
            stats["sieve_positions"] += length
            stats["expanded"] += len(xs)
            stats["extra_native_high"] += len(high)-count
    return out.getvalue(),stock_out.getvalue(),per


def run(args):
    rows = [r for r in profile.records(args.manifest) if r["seed"] == "104471" and int(r["id"]) <= 32]
    if (len(rows) != 33 or [int(r["bits"]) for r in rows] != list(range(72,105)) or
            [int(r["id"]) for r in rows] != list(range(33))):
        raise ValueError("expected the first example at each bit length")
    cases = {r["n_hex"] for r in rows}
    raw = subprocess.run([str(args.directory.resolve()/"qs-profile")],
                         input="".join(r["n_hex"]+"\n" for r in rows),text=True,capture_output=True)
    if raw.returncode:
        raise RuntimeError(f"native trace failed {raw.returncode}: {raw.stderr[-800:]}")
    augmented,stock,per = expanded(raw.stderr,cases)
    dst = io.StringIO()
    stock_totals = normalized(stock,cases,dst)
    if read_stock(args.reference,cases) != dst.getvalue():
        raise ValueError("stock stream differs from unmodified-score trace")
    with args.trace.open("w") as dst:
        totals = normalized(augmented,cases,dst)
    result = list(csv.DictReader(io.StringIO(raw.stdout),delimiter="\t"))
    if [r["n_hex"] for r in result] != [r["n_hex"] for r in rows]:
        raise ValueError("missing stock results")
    with args.evidence.open("w") as dst:
        print("# First 33 inputs of seed 104471. Offset is nearest integer to 3 * log(2) * native log scale.",file=dst)
        print("# Native input/attempt/base/polynomial/row/solver trace exactly matches the original extraction.",file=dst)
        keys = ["seed","id","bits","n_hex","polynomials","sieve_positions","min_cut","max_cut","native","expanded","extra_native_high","stored","solves"]
        writer=csv.DictWriter(dst,keys,delimiter="\t",lineterminator="\n")
        writer.writeheader()
        for r,obs in zip(rows,result,strict=True):
            n=r["n_hex"]
            s=totals[n]
            p=per[n]
            if (s["survivors"] != p["expanded"] or stock_totals[n]["survivors"] != p["native"] or
                    any(s[k] != stock_totals[n][k] for k in ["polynomials","solves","attempts","stored"]) or
                    int(obs["scan_survivors"]) != p["native"] or int(obs["polynomials"]) != s["polynomials"] or
                    sorted(int(x,16) for x in obs["factors_hex"].split(",")) != sorted((int(r["p_hex"],16),int(r["q_hex"],16)))):
                raise ValueError(f"native reconciliation mismatch at {n}")
            writer.writerow({**{k:r[k] for k in ["seed","id","bits","n_hex"]},**p,
                             **{k:s[k] for k in ["polynomials","stored","solves"]}})
    print(f"{len(rows)} inputs; {sum(r['sieve_positions'] for r in per.values())} positions; "
          f"{sum(r['native'] for r in per.values())} native and {sum(r['expanded'] for r in per.values())} relaxed survivors")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest="cmd",required=True)
    b=s.add_parser("build")
    for k in ("yafu","directory","gmp"): b.add_argument(k,type=Path)
    r=s.add_parser("run")
    for k in ("directory","manifest","reference","trace","evidence"): r.add_argument(k,type=Path)
    args=p.parse_args()
    if args.cmd == "build":
        profile.build(args.yafu,args.directory,args.gmp,instrument)
    else:
        run(args)
