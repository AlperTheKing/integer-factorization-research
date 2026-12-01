"""Compare full default VO with Rust cofactor refinement on 24 fixed inputs."""
import argparse
import csv
import ctypes as C
import json
from math import gcd
from pathlib import Path
import random
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"reference"))
from bench import Api, bind, measure


class Info(C.Structure):
    _fields_ = [(k,C.c_uint64) for k in ("first_polys","first_deps","final_polys","final_deps")]
    _fields_ += [("first",C.c_uint64*4)] + [(k,C.c_int) for k in ("stop","blocks","fallback")]


def read_tsv(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter="\t"))


def write_tsv(path, rows):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def observed_ends(rows, idx, n, target):
    parts = [n]
    first = None
    for row in rows:
        if int(row["idx"]) != idx:
            continue
        g = int(row["native_factor"])
        if not g:
            continue
        if first is None:
            first = (g,int(row["polys"]),int(row["dep"]))
        refined = []
        for part in parts:
            shared = gcd(part,g)
            refined.extend(d for d in (shared,part//shared) if d>1)
        parts = sorted(refined)
        if parts == target:
            return first, (int(row["polys"]),int(row["dep"]))
    raise ValueError(("observer did not reach target",idx))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for k in ("stock","retained","forced","a4"):
        ap.add_argument("--"+k,required=True,type=Path)
    a = ap.parse_args()
    cases = []
    for r in read_tsv(HERE.parent/"inputs.tsv"):
        labels=sorted(int(r[k]) for k in ("p0","p1","p2","p3") if r[k])
        cases.append((int(r["idx"]),r["panel"],len(labels),int(r["n"]),labels))
    observed = read_tsv(HERE.parent/"observed/dependencies.tsv")
    apis = {k:Api(getattr(a,k)) for k in ("stock","retained","forced")}
    a4 = bind(C.CDLL(str(a.a4.resolve())),"a4pair_verdict",[C.c_uint64,C.c_uint64],C.c_int)
    def run(arm, case):
        idx,panel,k,n,labels = case
        values, verdicts, _, ok, split, full = measure(apis[arm],arm,idx,n,a4)
        if not ok or labels!=values or any(v not in (1,2) for v in verdicts):
            raise ValueError((idx,arm,values,verdicts))
        return dict(idx=idx,panel=panel,k=k,values=",".join(map(str,values)),
                    a4=",".join(map(str,verdicts)),arm=arm,extract_ns=split,full_ns=full)
    work, calls = [], []
    try:
        for case in cases:
            idx,_,_,n,labels=case
            first,end=observed_ends(observed,idx,n,labels)
            for arm in ("retained","forced"):
                run(arm,case)
                info=Info()
                bind(apis[arm].lib,"fixture_details",[C.POINTER(Info)],None)(C.byref(info))
                first_factor=sum(w<<(64*j) for j,w in enumerate(info.first))
                if (first_factor,info.first_polys,info.first_deps)!=first:
                    raise ValueError(("first observed event",idx,arm))
                if arm=="retained" and ((info.final_polys,info.final_deps)!=end or info.stop!=1 or info.fallback):
                    raise ValueError(("retained endpoint",idx,end,info.final_polys,info.final_deps,info.stop))
                if arm=="forced" and (info.stop!=3 or info.fallback==0 or info.first_deps!=info.final_deps):
                    raise ValueError(("forced fallback",idx))
                work.append(dict(idx=idx,arm=arm,first_factor=first_factor,first_polys=info.first_polys,
                                 first_deps=info.first_deps,stop_polys=info.final_polys,stop_deps=info.final_deps,
                                 stop_code=info.stop,blocks=info.blocks,fallback_blocks=info.fallback))
        for k in (3,4):
            case=next(c for c in cases if c[2]==k)
            for arm in ("stock","retained"):
                run(arm,case)
        for rep in range(8):
            order = cases.copy()
            random.Random(719340+rep).shuffle(order)
            for case in order:
                arms = ("stock","retained") if (rep+case[0])%2==0 else ("retained","stock")
                for slot,arm in enumerate(arms):
                    calls.append(dict(rep=rep,slot=slot,**run(arm,case)))
        write_tsv(HERE/"calls.tsv",calls)
        write_tsv(HERE/"work.tsv",work)
    finally:
        for api in apis.values():
            api.close()
    out={}
    for k in (3,4):
        groups=[[c[0] for c in cases if c[1]==tag and c[2]==k] for tag in ("a","b")]
        times={(arm,i):median([c["full_ns"] for c in calls if c["arm"]==arm and c["idx"]==i]) for g in groups for i in g for arm in ("stock","retained")}
        def ratio(ids):
            return sum(times["stock",i] for i in ids)/sum(times["retained",i] for i in ids)
        both=groups[0]+groups[1]
        rng=random.Random(481301+k)
        dist=sorted(ratio(rng.choices(groups[0],k=6)+rng.choices(groups[1],k=6)) for _ in range(10000))
        out[k]={"inputs":len(both),"stock_ms":mean(times["stock",i] for i in both)/1e6,
                "retained_ms":mean(times["retained",i] for i in both)/1e6,"stock_over_retained":ratio(both),
                "panel_ratios":[ratio(g) for g in groups],"interval95":[dist[249],dist[9749]],
                "retained_wins":sum(times["retained",i]<times["stock",i] for i in both)}
    (HERE/"summary.json").write_text(json.dumps(out,indent=2)+"\n")


if __name__=="__main__":
    main()
