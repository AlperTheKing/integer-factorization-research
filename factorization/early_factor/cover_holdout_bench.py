"""Frozen scheduling and complete native requests for the Y/Z exponent-cover trial."""
from collections import Counter
from datetime import datetime,timezone
import csv
import gzip
import json
import os
from pathlib import Path
import random
import sys
from unittest.mock import patch

from cover_holdout_population import HERE,FROZEN,OUTPUT,checked_rows,cases,digest
from early_bench import MAIN,NATIVE,OUT,compare,freeze,read_rows,STAGES,SELECT

LIMIT=12_000_000_000
ROTS=range(4)
COVER=OUT/"early_primitive/driver"
YAMA=OUT/"early_yama/driver"
ARMS={a:(COVER,{"FACTOR_COVER":a}) for a in
      ("off","dense65","denseN","primitive65","primitiveN","scaled65","scaledN","primes65")}
ARMS.update(native=(NATIVE,{"EARLY_FACTOR_MODE":"stock"}),
            msiqs_q9=(MAIN,{"SIQS_MAIN_WORKERS":"1","SIQS_MAIN_Q9":"1"}),yama=(YAMA,{}))
DEFAULTS={"EARLY_FACTOR_MODE":"stock","FACTOR_STRIDE":"off","FACTOR_COVER":"off",
          "SIQS_MAIN_Q9":"0","SIQS_MAIN_WORKERS":"1","OMP_NUM_THREADS":"1"}
PINS=HERE/"cover_holdout_pins.json"
ROSTER=HERE/"cover_holdout_roster.json"

def order(group,rot):
    ids=sorted(group)
    random.Random(f"cover-holdout/YZ/order/{rot}").shuffle(ids)
    for ident in ids:
        methods=list(ARMS)
        random.Random(f"cover-holdout/YZ/provider/{rot//2}/{ident}").shuffle(methods)
        for a in methods[::(-1 if rot%2 else 1)]: yield ident,a

def scheduling_check(ids):
    for pair in (0,2):
        slots=[]
        for r in (pair,pair+1):
            plan=list(order(ids,r))
            assert len(plan)==len(set(plan))==len(ids)*len(ARMS)
            slots.append({key:j%len(ARMS) for j,key in enumerate(plan)})
        assert all(slots[0][key]+slots[1][key]==len(ARMS)-1 for key in slots[0])

def path(rot):
    return HERE/f"cover_holdout_{rot}.tsv.gz"

def preregister(action):
    files=[Path(__file__),HERE/"cover_holdout_analysis.py",HERE/"cover_holdout_protocol.md",FROZEN]
    core=dict(arms={a:dict(binary=str(exe),env=DEFAULTS|v) for a,(exe,v) in ARMS.items()},
              rotations=list(ROTS),deadline_ns=LIMIT,sha256={p.name:digest(p) for p in files})
    if action=="register" and not ROSTER.exists():
        assert not OUTPUT.exists()
        with ROSTER.open("x") as f:
            json.dump(dict(frozen_utc=datetime.now(timezone.utc).isoformat(),plan=core),f,indent=2)
            f.write("\n")
    assert json.loads(ROSTER.read_text())["plan"]==core

def design():
    receipt_files=[HERE/"primitive_build.json",HERE/"native_build.json",SELECT/"mainline_build.json",HERE/"yama_build.json"]
    paths={Path(__file__),HERE/"cover_holdout_analysis.py",HERE/"cover_holdout_population.py",
           HERE/"cover_holdout_protocol.md",HERE/"cover_holdout_labels.json",FROZEN,OUTPUT,ROSTER,
           STAGES/"compare_results.py",STAGES/"compare.py",compare.A4,compare.RUST,compare.RESIDUAL, *receipt_files}
    exes={p for p,e in ARMS.values()}
    for receipt in receipt_files:
        build=json.loads(receipt.read_text())
        hashes=build["sha256"]
        for name,h in hashes.items():
            p=Path(name)
            if p in exes or p.suffix==".dylib":
                assert digest(p)==h
                paths.add(p)
    assert exes<=paths
    applied=HERE/"primitive_check.json"
    if applied.exists(): paths.add(applied)
    return dict(arms={a:dict(binary=str(exe),env=DEFAULTS|v) for a,(exe,v) in ARMS.items()},
                rotations=list(ROTS),limit_ns=LIMIT,sha256={str(p):digest(p) for p in sorted(paths)})

def run(group):
    assert json.loads(PINS.read_text())==design()
    compare.LIMIT=LIMIT
    compare.ARMS={a:exe for a,(exe,_) in ARMS.items()}
    for rot in ROTS:
        dest=path(rot);tmp=dest.with_suffix(".partial");plan=list(order(group,rot))
        if dest.exists():
            existing=read_rows(dest)
            assert [(r["id"],r["arm"]) for r in existing]==plan and all(int(r["rot"])==rot for r in existing)
            continue
        assert not tmp.exists(),tmp
        states=Counter()
        with gzip.open(tmp,"wt",newline="") as f:
            writer=None
            for slot,(ident,arm) in enumerate(plan):
                with patch.dict(os.environ,DEFAULTS|ARMS[arm][1]):
                    r=compare.request(group[ident],arm,rot,slot)
                if writer is None:
                    writer=csv.DictWriter(f,fieldnames=r.keys(),delimiter="\t",lineterminator="\n")
                    writer.writeheader()
                writer.writerow(r)
                states[r["status"]]+=1
                if (slot+1)%len(ARMS)==0:f.flush()
        tmp.replace(dest)
        print(rot,states,flush=True)

if __name__=="__main__":
    action=sys.argv[1]
    scheduling_check([r["id"] for r in checked_rows()])
    preregister(action)
    if action in ("check","register"): pass
    elif action=="freeze":
        cases(); freeze(PINS,design())
    elif action=="run":run(cases())
    else:raise ValueError(action)
