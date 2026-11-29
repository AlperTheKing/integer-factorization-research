"""Count polynomials, visited positions and survivors for matched multiplier choices.

build YAFU_CHECKOUT BUILD_DIRECTORY GMP_PREFIX
run BUILD_DIRECTORY INPUT_MANIFEST STOCK_TRACE_COUNTS TIMED_MULTIPLIERS OUTPUT
"""
import argparse
import csv
import io
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from multiplier_build import header, instrument
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"cm104"))
from kmpqs_profile import records, replace_once


def add_counters(source, variant):
    core = "mpqs" if variant == 1 else "mpqs3"
    anchor = f"{core}_choose_multiplier(qs);\n  {core}_choose_parameter(qs, retry);"
    source = replace_once(source, anchor, anchor + """
  if (work_attempts && work_k != qs->multiplier) abort();
  ++work_attempts; work_k = qs->multiplier;""")
    anchor = f"ev={core}_evaluate(qs);"
    source = replace_once(source, anchor, anchor + """
    ++work_polys; work_positions += qs->sievelen; work_hits += ev;""")
    return ("extern unsigned work_k, work_attempts, work_polys, work_hits;\n"
            "extern unsigned long long work_positions;\n" + source)


def build(args):
    src,out,gmp = [p.resolve() for p in (args.yafu,args.directory,args.gmp)]
    if out == src or src in out.parents:
        raise ValueError("build outside pinned checkout")
    out.mkdir(exist_ok=True,parents=True)
    archive = out/"stock/libasal_kmpqs.a"
    subprocess.run(["sh", str(HERE.parent/"batch104/build_qs.sh"),str(src),str(archive.parent),
                    str(gmp/"include")],check=True)
    (out/"moment_weights.h").write_text(header())
    kdir=src/"factor/kmpqs"
    includes = [kdir,src/"arith/limb",src/"ytools",src/"include",gmp/"include"]
    cc = [os.environ.get("CC","cc"),"-std=gnu11","-O3","-DNDEBUG","-DKMPQS_NO_SIMD",
          *["-I"+str(p) for p in includes]]
    for kind in ("stock","moment"):
        paths = []
        for v in (1,3):
            source = (kdir/f"kmpqs{v}.c").read_text()
            if kind == "moment":
                source = instrument(source,v)
            local = out/f"{kind}{v}.c"
            local.write_text(add_counters(source,v))
            paths.append(str(local))
        subprocess.run([*cc,*paths,str(HERE/"work.c"),str(archive),"-L"+str(gmp/"lib"),
                        "-lgmp","-lm","-o",str(out/("work-"+kind))],check=True)


def run(args):
    manifest = list(records(args.manifest))
    ns = [r["n_hex"] for r in manifest]
    stock = {r["n_hex"]:r for r in records(args.counts)}
    timed = {(r["n_hex"],int(r["method"])):r for r in records(args.timings)}
    if len(ns) != 198 or len(set(ns)) != 198 or set(ns) != set(stock):
        raise ValueError("expected common 198-input corpus")
    by = {}
    measures = ("attempts","polynomials","positions","survivors")
    labels = {0:"stock",1:"moment-0",2:"moment-1/4",**{j:f"rank-{j-3}" for j in range(4,12)}}
    comparisons = sorted(set(int(r["seed"]) for r in manifest))
    for method,label in labels.items():
        binary = args.directory/("work-moment" if method else "work-stock")
        text = subprocess.check_output([str(binary.resolve()),str(method)],input="".join(n+"\n" for n in ns),text=True)
        result = list(csv.DictReader(io.StringIO(text),delimiter="\t"))
        if [r["n_hex"] for r in result] != ns:
            raise ValueError("counter replay lost inputs")
        for ref,row in zip(manifest,result,strict=True):
            n = ref["n_hex"]
            k = int(row["k"])
            if (sorted(int(row[p],16) for p in ("p_hex","q_hex")) != sorted(int(ref[p],16) for p in ("p_hex","q_hex")) or
                k != int(timed[n,method or 4]["k"]) or int(timed[n,method]["fallback"]) or
                not method and any(int(row[p]) != int(stock[n][p]) for p in ("attempts","polynomials","survivors"))):
                raise ValueError("counts, chosen k or certified factor mismatch")
            v = tuple(int(row[m]) for m in measures)
            if any(v != earlier[1] for j in labels if j < method and (earlier:=by[n,j])[0] == k):
                raise ValueError("same multiplier produced different work")
            if method == 4 and (k,v) != by[n,0]:
                raise ValueError("rank 1 differs from native")
            by[n,method] = k,v
    for n in ns:
        feasible = {by[n,j][0] for j in range(4,12)}
        if not {by[n,j][0] for j in (0,1,2)} <= feasible:
            raise ValueError("rank enumeration missed a selected multiplier")
    with args.output.open("w") as f:
        print("# Scalar, counts only. Original stock and score-patched source; stock parameter tables and stopping rules unchanged; selected row can depend on k.",file=f)
        fields=["seed","id","bits","n_hex","method","k",*measures]
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(fields)
        for r in manifest:
            for j,label in labels.items():
                k,v=by[r["n_hex"],j]
                w.writerow([*(r[key] for key in fields[:4]),label,k,*v])
    print("seed\tmethod\tinputs\tsame_k_as_stock\tpolynomials\tpositions\tsurvivors\tstock_per_poly\tstock_per_position\tstock_per_survivor")
    for seed in [*comparisons,"all"]:
        ids = [r["n_hex"] for r in manifest if seed == "all" or int(r["seed"]) == seed]
        stock_sums = [sum(by[n,0][1][i] for n in ids) for i in range(1,4)]
        for j,label in labels.items():
            sums = [sum(by[n,j][1][i] for n in ids) for i in range(1,4)]
            same = sum(by[n,j][0] == by[n,0][0] for n in ids)
            print(seed,label,len(ids),same,*sums,*(f"{a/b:.4f}" for a,b in zip(stock_sums,sums)),sep="\t")
        # Separately minimize each unit of work. These minima may choose
        # different multipliers, and a factorization cannot observe them first.
        best = [sum(min(by[n,j][1][i] for j in range(4,12)) for n in ids) for i in range(1,4)]
        print(seed,"minimum-by-unit",len(ids),"-",*best,*(f"{a/b:.4f}" for a,b in zip(stock_sums,best)),sep="\t")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("build")
    for k in ("yafu","directory","gmp"): b.add_argument(k,type=Path)
    r=sub.add_parser("run")
    for k in ("directory","manifest","counts","timings","output"): r.add_argument(k,type=Path)
    args=p.parse_args()
    if args.cmd == "build": build(args)
    else: run(args)
