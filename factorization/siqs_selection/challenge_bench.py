"""Freeze and run Q/R/S/T whole-request measurements on complete factorization services."""
import argparse
from collections import Counter
import csv
import gzip
import json
from math import gcd,prod
import os
from pathlib import Path
import random
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
STAGES=HERE.parent/"siqs_stages"
sys.path.insert(0,str(STAGES))
import compare
from challenge_panel import PANELS,draw
from compare import A4,RUST,RESIDUAL,STOCK,freeze,read_rows,sha

PINS=HERE/"challenge_pins.json"
LIMIT=12_000_000_000
ROTS=range(4)
ROUTER=STOCK.parent/"siqs_selection/driver"
MAIN=STOCK.parent/"siqs_selection_main/driver"


def cases():
    rows=read_rows(HERE/"challenge_inputs.tsv.gz")
    expected={r["id"]:r for r in draw()}
    assert len(rows)==len(expected)==104
    result={}
    for row in rows:
        ident=row["id"]
        e=expected[ident]
        assert ident not in result and str(e["bits"])==row["bits"] and e["n_hex"]==row["n_hex"]
        vector=[(int(p,16),int(k)) for p,k in (v.split("^") for v in row["factors"].split(","))]
        assert all(p>=2 and k>=1 for p,k in vector)
        assert len(vector)==len({p for p,k in vector}) and sorted(vector)==vector
        assert prod(p**k for p,k in vector)==int(row["n_hex"],16)
        assert gcd(*(k for p,k in vector))==int(row["max_exponent"])
        result[ident]=row
    return result


def arms():
    fit=json.loads((HERE/"selection_fit.json").read_text())
    eligible=[r for r in read_rows(HERE/"selection_grid.tsv") if r["panel"]=="op"
              and r["scorable"]=="True" and r["supported"]=="True" and int(r["threshold"]) not in (0,513)]
    grid=json.loads((HERE/"selection_design.json").read_text())["candidates"]
    mix=int(min(eligible,key=lambda r:(float(r["mean_ms"]),grid.index(int(r["threshold"]))))["threshold"])
    thresholds=list(dict.fromkeys([513,0,fit["rule_parameter"],mix,fit["observed_16_MiB_parameter"]]))
    assert None not in thresholds and thresholds==[513,0,-144,176]
    drivers={"stock":(STOCK,{})}
    for t in thresholds:
        drivers[f"router_{t}"]=(ROUTER,{"SIQS_LEAF_THRESHOLD":str(t)})
    for q in (0,1):
        drivers[f"main_q{q}"]=(MAIN,{"SIQS_MAIN_Q9":str(q),"SIQS_MAIN_WORKERS":"1"})
    return drivers


def schedule(group,rot,methods):
    ids=sorted(group)
    random.Random(f"terminal-challenge-inputs/v1/{rot}").shuffle(ids)
    for ident in ids:
        order=list(methods)
        random.Random(f"terminal-challenge-arms/v1/{rot//2}/{ident}").shuffle(order)
        if rot%2:
            order.reverse()
        for arm in order:
            yield ident,arm


def schedule_check(group,methods):
    arms_n=len(methods)
    for a,b in ((0,1),(2,3)):
        seats=[]
        for rot in (a,b):
            plan=list(schedule(group,rot,methods))
            assert len(plan)==len(group)*arms_n and len(set(plan))==len(plan)
            seats.append({k:pos%arms_n for pos,k in enumerate(plan)})
        assert all(seats[0][k]+seats[1][k]==arms_n-1 for k in seats[0])


def manifest(group,drivers):
    local=[HERE/name for name in ("challenge_protocol.md","challenge_panel.py","challenge_population.json",
           "challenge_inputs.tsv.gz","challenge_bench.py","challenge_analysis.py","selection_design.json",
           "selection_fit.json","selection_grid.tsv","build_router.json","router_check.json","router.h","router.rs")]
    baseline=[STAGES/name for name in ("compare.py","compare_results.py","controls.py","comparison_pins.json")]
    shared=[A4,RUST,RESIDUAL,STOCK,ROUTER,MAIN,ROUTER.parent/"libexternal_gmp_siqs.dylib"]
    main_receipt=HERE/"mainline_build.json"
    main_hashes=json.loads(main_receipt.read_text())["sha256"]
    main_deps=[Path(p) for p in main_hashes if Path(p).parent==MAIN.parent and Path(p).suffix==".dylib"]
    assert all(MAIN.parent/name in main_deps for name in ("libupstream_siqs.dylib","libq9_siqs.dylib"))
    assert all(sha(p)==main_hashes[str(p)] for p in [MAIN,*main_deps])
    shared+=main_deps
    router_receipt=json.loads((HERE/"build_router.json").read_text())["sha256"]
    assert all(sha(p)==router_receipt[str(p)] for p in (ROUTER,ROUTER.parent/"libexternal_gmp_siqs.dylib"))
    return dict(request_limit_ns=LIMIT,rotations=list(ROTS),requests=len(group)*len(drivers)*len(ROTS),
                input_counts=dict(Counter(i[0] for i in group)),arms={a:dict(binary=str(p),env=env)
                    for a,(p,env) in drivers.items()},primary="router_513",best_mixed="router_-144",
                resource_candidate="router_176",sha256={str(p):sha(p) for p in
                    sorted(set(local+baseline+shared+[main_receipt,HERE.parent/"power_dispatch/tifa_check.py",
                    HERE.parent/"power_dispatch/tifa_build.json"]))})


def raw_file(rot):
    return HERE/f"challenge_{rot}.tsv.gz"


def run(group,drivers):
    assert json.loads(PINS.read_text())==manifest(group,drivers)
    compare.LIMIT=LIMIT
    compare.ARMS={arm:path for arm,(path,env) in drivers.items()}
    for rot in ROTS:
        dest=raw_file(rot)
        temp=dest.with_name(dest.name+".partial")
        if dest.exists():
            expected=list(schedule(group,rot,drivers))
            finished=read_rows(dest)
            assert [(r["id"],r["arm"]) for r in finished]==expected
            continue
        if temp.exists():
            raise RuntimeError(f"incomplete rotation requires recovery from its preserved log: {temp}")
        counts=Counter()
        with gzip.open(temp,"wt",newline="") as stream:
            writer=None
            for slot,(ident,arm) in enumerate(schedule(group,rot,drivers)):
                # Assure the exact same otherwise-default modes no matter what
                # variables a caller has exported in their login shell.
                env={"SIQS_LEAF_THRESHOLD":"513","SIQS_MAIN_Q9":"0","SIQS_MAIN_WORKERS":"1"}
                env.update(drivers[arm][1])
                with patch.dict(os.environ,env):
                    row=compare.request(group[ident],arm,rot,slot)
                if writer is None:
                    writer=csv.DictWriter(stream,fieldnames=list(row),delimiter="\t",lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
                counts[row["status"]]+=1
                if (slot+1)%len(drivers)==0:
                    stream.flush()
        temp.replace(dest)
        print("rotation",rot,counts,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("check-design","freeze","run"))
    action=parser.parse_args().action
    group=cases(); drivers=arms()
    schedule_check(group,drivers)
    if action=="check-design":
        print(len(group),list(drivers),len(ROTS),"reversed rotations")
    elif action=="freeze":
        freeze(PINS,manifest(group,drivers))
    else:
        run(group,drivers)
