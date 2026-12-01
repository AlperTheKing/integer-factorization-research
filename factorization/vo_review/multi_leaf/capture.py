"""Observe the native VO208 dependency tests on the fixed multi-prime panel."""
import argparse
import csv
import ctypes as C
import hashlib
from math import gcd, prod
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parent
sys.path.insert(0, str(REVIEW / "measure"))
from run import Solver, Stats, bind, COUNTS

PINS = {
    "vo_siqs208.c": "ce51ed51f7675de755d9bd48952fa40f1c81b2c80da5251acee6d3d3edbc1c8b",
    "vo_siqs208.h": "c961da9eb5388c5b49c80f01ebb80301bc3512180b1b3424d65dd4129063f04d",
    "inputs.tsv": "9000bccea26a8d88a306ac59a95d73c2a8ce52ac59237d6095f225947bcbba65",
}
FIELDS = ("dep polys families row_id lpfree relations active x y native_factor "
          "cands surv_cands full_rels lp1_rels lp_cycles").split()


def pinned(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != PINS[path.name]:
        raise ValueError(f"revision mismatch: {path}")
    return path


def replace_once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f"observer anchor not unique: {old}")
    return s.replace(old,new)


def build(src, tmp, rows):
    stock = pinned(src / "vo_siqs208.c")
    shutil.copyfile(pinned(src / "vo_siqs208.h"),tmp / "vo_siqs208.h")
    observed = tmp / "capture.c"
    observer = (HERE / "observer.inc").read_text().replace(
        "LEAF_FIXTURE_NUMBERS", ",\n".join('"'+str(int(r["n"]))+'"' for r in rows))
    s = stock.read_text()
    marker = "static void la_insert_deferred("
    s = replace_once(s,marker,observer+"\n"+marker)
    marker = "    if (st) st->deps_tested++;"
    s = replace_once(s,marker,marker+"\n    leaf_active = 0;")
    marker = "            u256 Y = mont256_from(Ym, mc);"
    s = replace_once(s,marker,marker+"\n            leaf_active = n_active_rels; leaf_x = X; leaf_y = Y;")
    marker = """        }
    }
#ifdef VO208_TIME_PHASES
    if (st) {
        clock_gettime(CLOCK_MONOTONIC, &ts1);
        st->ms_la"""
    s = replace_once(s,marker,marker.replace("#ifdef VO208_TIME_PHASES",
                    "    leaf_dependency(ctx, st, rid);\n#ifdef VO208_TIME_PHASES"))
    marker = "    if (stats) memset(stats, 0, sizeof(*stats));"
    s = replace_once(s,marker,"    if (!stats) abort();\n    if (!leaf_enter(N)) return u256_zero();\n"+marker)
    marker = "#endif\n            if (!u256_is_zero(ctx->found_factor)) break;"
    s = replace_once(s,marker,marker.replace("#endif\n","#endif\n            leaf_poly_end(ctx, stats);\n"))
    marker = "    return ctx->found_factor;"
    s = replace_once(s,marker,"""    if (!u256_is_zero(leaf_first) && u256_is_zero(ctx->found_factor)) {
        leaf_reason = ctx->n_lpfree >= target_lpfree ? "native_row_quota" : "native_attempt_end";
        return leaf_first;
    }
"""+marker)
    observed.write_text(s)
    for tag, inp in (("stock",stock),("observer",observed)):
        subprocess.run(["clang","-dynamiclib","-O3","-DNDEBUG","-fno-vectorize",
                        "-fno-slp-vectorize",str(inp),"-lm","-o",str(tmp/(tag+".dylib"))],check=True)


def check_event(n, r):
    if not int(r["active"]):
        if r["x"] or r["y"] or int(r["native_factor"]):
            raise ValueError("inconsistent empty dependency")
        return
    x,y = int(r["x"]),int(r["y"])
    if not 0 <= x < n or not 0 <= y < n or (x*x-y*y)%n:
        raise ValueError("invalid native square congruence")
    native = next((g for g in (gcd(x-y,n),gcd(x+y,n)) if 1 < g < n),0)
    if native != int(r["native_factor"]):
        raise ValueError("incorrect native extraction")


def trial(rows, tmp):
    deps, work = [], []
    stock,probe = [Solver(n,tmp/(n+".dylib")) for n in ("stock","observer")]
    start = bind(probe.lib,"leaf_open",[C.c_char_p,C.c_uint],C.c_int)
    finish = bind(probe.lib,"leaf_close",[C.POINTER(Stats)],C.c_char_p)
    scratch = tmp / "rows.tsv"
    try:
        for ordinal,fixture in enumerate(rows):
            idx,k,n = (int(fixture[key]) for key in ("idx","k","n"))
            labels = [int(fixture["p"+str(i)]) for i in range(k)]
            if prod(labels) != n or n.bit_length() != 130 or len(set(labels)) != k:
                raise ValueError("invalid fixture")
            g,clean = stock.factor(n,True)
            if not 1 < g < n or n%g:
                raise ValueError(("stock failed",idx,g))
            if not start(bytes(scratch),ordinal):
                raise OSError(scratch)
            result,stats = probe.factor(n,True)
            first = Stats()
            reason = finish(C.byref(first)).decode("ascii")
            with scratch.open() as f:
                events = list(csv.DictReader(f,fieldnames=FIELDS,delimiter="\t"))
            for i,r in enumerate(events,1):
                if int(r["dep"]) != i or (i > 1 and int(events[i-2]["polys"]) > int(r["polys"])):
                    raise ValueError("nonchronological dependency")
                check_event(n,r)
                deps.append([idx,k,*[r[key] for key in FIELDS]])
            first_event = next((r for r in events if int(r["native_factor"])),None)
            if first_event:
                if (int(first_event["native_factor"]) != g or result != g or
                    any(getattr(first,key) != getattr(clean,key) for key in COUNTS)):
                    raise ValueError(("first divisor or work mismatch",idx))
                if not (stats.polys-first.polys <= 512 and stats.deps_tested-first.deps_tested <= 24):
                    raise ValueError("observation ran past horizon")
            elif reason != "native_retry" and result != g:
                raise ValueError(("observed non-LA outcome differs",idx))
            if stats.deps_tested != len(events):
                raise ValueError("missing dependency observation")
            work.append([idx,k,g,reason,*(getattr(clean,key) for key in COUNTS),
                         *(getattr(stats,key) for key in COUNTS)])
    finally:
        stock.close()
        probe.close()
    return deps,work


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--out",type=Path,default=HERE/"observed")
    args = parser.parse_args()
    with pinned(HERE/"inputs.tsv").open() as f:
        rows = list(csv.DictReader(f,delimiter="\t"))
    with tempfile.TemporaryDirectory() as d:
        temp = Path(d)
        build(args.source,temp,rows)
        deps,work = trial(rows,temp)
    args.out.mkdir(parents=True,exist_ok=True)
    files = [("dependencies",["idx","k",*FIELDS],deps),
             ("work",["idx","k","stock_factor","stop",*["stock_"+k for k in COUNTS],
                      *["final_"+k for k in COUNTS]],work)]
    for name,header,records in files:
        with (args.out/(name+".tsv")).open("w",newline="") as f:
            writer = csv.writer(f,delimiter="\t",lineterminator="\n")
            writer.writerow(header)
            writer.writerows(records)


if __name__ == "__main__":
    main()
