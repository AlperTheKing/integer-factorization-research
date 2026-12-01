"""Four-arm complete timing on the frozen two-, three- and four-prime fixtures."""
import argparse
import csv
import ctypes as C
import hashlib
import json
from math import prod
from pathlib import Path
import random
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"retained"))
from time_fixture import Api, Info, bind, measure, read_tsv, write_tsv

ARMS = ("retained","vo_default","tifa","msiqs")
INPUT_HASH = "7067877bc36f4e0a72edb2c0a17c281a1a8ef122503b2a11caf10c6d11940bea"
A4_HASH = "53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae"


def check_file(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"unexpected file {path}")


def summarize(calls):
    out = []
    for k in (2,3,4):
        cells = [r for r in calls if int(r["k"]) == k]
        by_seed = [sorted({int(r["idx"]) for r in cells if r["panel"]==p}) for p in ("a","b")]
        ids = by_seed[0]+by_seed[1]
        if [len(g) for g in by_seed] != [4,4]:
            raise ValueError("incomplete seed strata")
        metrics = {}
        for arm in ARMS:
            for idx in ids:
                rows = [r for r in cells if r["arm"]==arm and int(r["idx"])==idx]
                if sorted(int(r["rep"]) for r in rows) != [0,1,2,3]:
                    raise ValueError("incomplete timing cells")
                metrics[arm,idx] = median(int(r["full_ns"]) for r in rows)
        def total(arm,subset):
            return sum(metrics[arm,i] for i in subset)
        rng = random.Random(904317+k)
        draws = [rng.choices(by_seed[0],k=4)+rng.choices(by_seed[1],k=4) for _ in range(10000)]
        for control in (*ARMS[1:],"best_fixed"):
            def best(g):
                return min(ARMS[1:],key=lambda a: total(a,g)) if control == "best_fixed" else control
            def ratio(g):
                return total(best(g),g) / total("retained",g)
            base = best(ids)
            boots = sorted(ratio(g) for g in draws)
            out.append(dict(k=k,control=control,selected=base,
                            retained_ms=total("retained",ids)/len(ids)/1e6,control_ms=total(base,ids)/len(ids)/1e6,
                            control_over_retained=ratio(ids),low95=boots[249],high95=boots[9749],
                            panel_a_ratio=ratio(by_seed[0]),panel_b_ratio=ratio(by_seed[1]),
                            retained_wins=sum(metrics["retained",i]<metrics[base,i] for i in ids)))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for item in ("references","retained","a4"):
        p.add_argument("--"+item,required=True,type=Path)
    args = p.parse_args()
    check_file(HERE/"inputs.tsv",INPUT_HASH)
    check_file(args.a4,A4_HASH)
    a4 = bind(C.CDLL(str(args.a4.resolve())),"a4pair_verdict",[C.c_uint64,C.c_uint64],C.c_int)
    paths = {s:args.references/(s+".dylib") for s in ARMS[1:]}
    paths.update({s:args.retained/(s+".dylib") for s in ("retained","forced")})
    for name,path in paths.items():
        receipt = "retained_build.json" if name in ("retained","forced") else "reference_build.json"
        hashes = json.loads((HERE/receipt).read_text())["sha256"]
        if hashes["inputs.tsv"] != INPUT_HASH:
            raise ValueError("library built on another fixture set")
        check_file(path,hashes[path.name])
    apis = {s:Api(p) for s,p in paths.items()}
    cases = []
    for r in read_tsv(HERE/"inputs.tsv"):
        labels = sorted(int(r[k]) for k in ("p0","p1","p2","p3") if r[k])
        k,n = int(r["k"]),int(r["n"])
        if len(labels)!=k or prod(labels)!=n:
            raise ValueError("invalid fixture")
        cases.append((int(r["idx"]),r["panel"],k,n,labels))
    def run(name, case):
        idx,panel,k,n,labels = case
        leaves, vs, _, ok, split, full = measure(apis[name],name,idx,n,a4)
        if not ok or leaves!=labels or any(v not in (1,2) for v in vs):
            raise ValueError(("incomplete factorization",idx,name,leaves,vs))
        return dict(idx=idx,panel=panel,k=k,arm=name,leaves=",".join(map(str,leaves)),
                    a4=",".join(map(str,vs)),extract_ns=split,full_ns=full)
    work,calls = [],[]
    try:
        for name,api in apis.items():
            if api.extract(24,False):
                raise ValueError(("out-of-panel index accepted",name))
        for case in cases:
            idx,_,k,n,_ = case
            baseline = apis["vo_default"].extract(idx,True)
            for name in ("retained","forced"):
                run(name,case)
                info = Info()
                bind(apis[name].lib,"fixture_details",[C.POINTER(Info)],None)(C.byref(info))
                divisor = sum(v<<(64*j) for j,v in enumerate(info.first))
                if baseline != [divisor] or n%divisor or not 1<divisor<n:
                    raise ValueError(("first-cut mismatch",idx,name,divisor,baseline))
                extra = info.final_deps-info.first_deps
                if extra>24 or info.final_polys-info.first_polys>512:
                    raise ValueError("retention budget exceeded")
                if k==2 and (extra or info.stop!=1 or info.blocks!=2 or info.fallback):
                    raise ValueError(("semiprime did not finish immediately",idx,name))
                if name=="forced" and k>2 and (extra or info.stop!=3 or info.fallback<1):
                    raise ValueError(("zero-budget fallback not used",idx))
                work.append(dict(idx=idx,k=k,arm=name,first_factor=divisor,first_deps=info.first_deps,
                                 final_deps=info.final_deps,first_polys=info.first_polys,final_polys=info.final_polys,
                                 stop=info.stop,blocks=info.blocks,fallback_blocks=info.fallback))
        for k in (2,3,4):
            case=next(c for c in cases if c[2]==k)
            for name in ARMS:
                run(name,case)
        for rep in range(4):
            order=cases.copy()
            random.Random(904317+rep).shuffle(order)
            for case in order:
                for slot in range(len(ARMS)):
                    name = ARMS[(case[0]+rep+slot)%len(ARMS)]
                    calls.append(dict(rep=rep,slot=slot,**run(name,case)))
    finally:
        for api in apis.values():
            api.close()
    write_tsv(HERE/"calls.tsv",calls)
    write_tsv(HERE/"work.tsv",work)
    write_tsv(HERE/"summary.tsv",summarize(calls))


if __name__ == "__main__":
    main()
