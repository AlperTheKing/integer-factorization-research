"""Compare every observed sign prefix to exact gcd refinement without labels."""
import argparse
from collections import defaultdict
import csv
from math import gcd, prod
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent


def read(file):
    with file.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def refine(blocks, cut):
    pieces = []
    for block in blocks:
        part = gcd(block, cut)
        if 1 < part < block:
            pieces.extend((part, block//part))
        else:
            pieces.append(block)
    return sorted(pieces)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("signs", type=Path, help="compiled signs.rs verifier")
    args = parser.parse_args()
    exe = args.signs.resolve()
    if subprocess.check_output([exe, "--census"]) != (HERE / "census.tsv").read_bytes():
        raise ValueError("abstract sign-span census differs")
    fixtures = read(HERE / "inputs.tsv")
    raw = HERE / "observed/dependencies.tsv"
    roots = read(raw)
    signs = list(csv.DictReader(subprocess.check_output(
        [exe, HERE / "inputs.tsv", raw], text=True).splitlines(), delimiter="\t"))
    if len(roots) != len(signs):
        raise ValueError("incomplete sign observations")
    events = defaultdict(list)
    for r, s in zip(roots, signs):
        if (r["idx"],r["dep"]) != (s["idx"],s["dep"]):
            raise ValueError("mismatched observation")
        events[int(r["idx"])].append((r,s))
    work = {int(r["idx"]): r for r in read(HERE / "observed/work.tsv")}
    with (HERE / "partitions.tsv").open("w",newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("idx","panel","k","first_dep","first_poly","first_block_sizes","complete_dep",
                    "complete_poly","extra_deps","extra_polys","rank_at_complete","complete_span_bits",
                    "final_blocks","final_rank","observations"))
        for fi in fixtures:
            i, k, n = (int(fi[key]) for key in ("idx","k","n"))
            primes = [int(fi[f"p{j}"]) for j in range(k)]
            if prod(primes) != n or len(set(primes)) != k:
                raise ValueError("incorrect ground truth")
            blocks = [n]
            first = complete = None
            columns = [0]*k
            endrank = 0
            for r, s in events[i]:
                dep, poly = int(r["dep"]),int(r["polys"])
                if int(r["active"]):
                    x,y = int(r["x"]),int(r["y"])
                    if (x*x-y*y)%n or gcd(y,n) != 1:
                        raise ValueError("outside the unit congruence model")
                    blocks = refine(blocks,gcd(x-y,n))
                tag = int(s["projective_signs"])
                groups = defaultdict(list)
                for j, p in enumerate(primes):
                    columns[j] = 2*columns[j] + ((tag >> j) & 1)
                    groups[columns[j]].append(p)
                if (sorted(prod(group) for group in groups.values()) != blocks or
                    len(blocks) != int(s["blocks"])):
                    raise ValueError(("CRT and gcd partitions disagree",i,dep))
                endrank = int(s["rank"])
                if first is None and len(blocks)>1:
                    if poly != int(work[i]["stock_polys"]) or dep != int(work[i]["stock_deps_tested"]):
                        raise ValueError("first split differs from native work")
                    first = dep,poly,"+".join(map(str,sorted(len(group) for group in groups.values())))
                if complete is None and len(blocks)==k:
                    complete = dep,poly,endrank,s["span_bits"]
            if len(events[i]) != int(work[i]["final_deps_tested"]):
                raise ValueError("missing dependency")
            fdep, fpoly, shape = first or (None,None,"")
            cdep, cpoly, crank, span = complete or (None,None,None,None)
            w.writerow((i,fi["panel"],k,fdep,fpoly,shape,cdep,cpoly,
                        cdep-fdep if complete else None,cpoly-fpoly if complete else None,
                        crank,span,len(blocks),endrank,len(events[i])))


if __name__ == "__main__":
    main()
