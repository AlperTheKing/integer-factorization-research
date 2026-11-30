"""Run existing complete-factorization waves with one or two one-worker residents."""
import argparse
from collections import Counter
from itertools import combinations
import json
import math
import os
from pathlib import Path
import random
from statistics import median
from unittest.mock import patch

from build_router import HERE,STAGES,SERVICE as ROUTER,ident
from mainline_build import SERVICE as MAIN
import queue_study as queue

ARMS={"combined":(ROUTER,513),"threshold176":(ROUTER,176),"embedded":(ROUTER,0),"mainline":(MAIN,513)}
BATCHES=("qr","st")
BLOCKS=4
PINS=HERE/"parallel_pins.json"
WAVES=HERE/"parallel_waves.tsv"
WORKERS=HERE/"parallel_workers.tsv"
ROWS=HERE/"parallel_rows.tsv.gz"


def design():
    chosen={}
    for c in queue.read_rows(HERE/"challenge_inputs.tsv.gz"):
        p,b,draw=c["id"].split("-")
        g="qr" if p in "qr" else "st"
        if int(draw)<(4 if g=="qr" else 3):
            assert c["panel"]==p and c["bits"]==b and c["id"] not in chosen
            chosen[c["id"]]=c
    assert len(chosen)==len({c["n_hex"] for c in chosen.values()})==56
    orders={}; sched={}
    for g in BATCHES:
        cases=sorted(i for i in chosen if i[0] in g)
        assert len(cases)==(32 if g=="qr" else 24)
        by=Counter((i[0],chosen[i]["bits"]) for i in cases)
        assert len(by)==8 and set(by.values())=={4 if g=="qr" else 3}
        roster=list(ARMS)
        random.Random("single-resident-factoring/v1/provider/"+g).shuffle(roster)
        sched[g]=[];orders[g]=[]
        for b in range(BLOCKS):
            ids=cases[:]
            random.Random(f"single-resident-factoring/v1/order/{g}/{b}").shuffle(ids)
            orders[g].append(ids)
            arms=[roster[(b+j)%4] for j in (0,1,3,2)]
            first=[[arm,1+((j+b)%2)] for j,arm in enumerate(arms)]
            sched[g].append(first+[[a,3-w] for a,w in reversed(first)])
        for arm in ARMS:
            for i in range(4):
                assert sum(seq[i][0]==arm for seq in sched[g])==1
            assert sum([arm,1] in seq[:4] for seq in sched[g])==2
        assert all(Counter((a,w) for a,w in seq)==Counter((a,w) for a in ARMS for w in (1,2)) for seq in sched[g])
    stages=Path(queue.__file__).resolve()
    deps={Path(__file__),HERE/"parallel_protocol.md",HERE/"challenge_inputs.tsv.gz",HERE/"challenge_population.json",
          HERE/"selection_fit.json",HERE/"mainline_check.json",HERE/"router_check.json",stages,
          queue.A4,queue.RUST,queue.RESIDUAL}
    for receipt in [HERE/"build_router.json",HERE/"mainline_build.json"]:
        deps.add(receipt)
        for file,h in json.loads(receipt.read_text())["sha256"].items():
            p=Path(file)
            if p in [ROUTER,MAIN] or p.suffix==".dylib":
                assert ident(p)==h
                deps.add(p)
    plan=dict(batch_orders=[list(BATCHES if b%2==0 else reversed(BATCHES)) for b in range(4)],
              arms={a:dict(executable=str(exe),SIQS_LEAF_THRESHOLD=t,SIQS_MAIN_Q9=0,SIQS_MAIN_WORKERS=1)
                    for a,(exe,t) in ARMS.items()},orders=orders,schedules=sched,
              whole_wave_deadline_seconds=queue.LIMIT,sha256={str(p):ident(p) for p in sorted(deps)})
    return chosen,plan


def execute(cases,plan):
    if any(p.exists() for p in (WAVES,WORKERS,ROWS)): raise RuntimeError("Registered results already exist")
    waves=[];workers=[];rows=[]
    with patch.dict(queue.DRIVERS,{a:d[0] for a,d in ARMS.items()},clear=True):
        for b,batches in enumerate(plan["batch_orders"]):
            for g in batches:
                for slot,(arm,n) in enumerate(plan["schedules"][g][b]):
                    env=dict(SIQS_LEAF_THRESHOLD=str(ARMS[arm][1]),SIQS_MAIN_Q9="0",SIQS_MAIN_WORKERS="1")
                    with patch.dict(os.environ,env):
                        wave,ws,rs=queue.run_wave(cases,plan["orders"][g][b],b,slot,arm,n)
                    waves.append(dict(batch=g,**wave))
                    workers.extend(dict(batch=g,**r) for r in ws)
                    rows.extend(dict(batch=g,**r) for r in rs)
                for file,group in [(WAVES,waves),(WORKERS,workers),(ROWS,rows)]: queue.save_rows(file,group)
                print(g,b,[w["status"] for w in waves[-8:]],flush=True)


def analyze(cases,plan):
    waves,worker_rows,rows=[queue.read_rows(p) for p in (WAVES,WORKERS,ROWS)]
    assert len(waves)==64
    times={}; summary=[]; ratios=[]
    all_a4=all_fallbacks=success=0
    for w in waves:
        g,b,slot,arm,k=w["batch"],int(w["block"]),int(w["slot"]),w["arm"],int(w["workers"])
        assert plan["schedules"][g][b][slot]==[arm,k] and (g,b,arm,k) not in times
        ids=plan["orders"][g][b]
        def same(r):
            return all(r[x]==w[x] for x in ("batch","block","slot","arm","workers"))
        rs=[r for r in rows if same(r)]
        ws=[r for r in worker_rows if same(r)]
        if w["status"]=="ok":
            assert len(rs)==len(ids) and len(ws)==k and int(w["completed"])==len(ids)
            assert [r["id"] for r in sorted(rs,key=lambda r:int(r["position"]))]==ids
            calls=0; backup=0
            for r in rs:
                assert r["status"]=="ok" and int(r["worker"])==int(r["position"])%k
                c=cases[r["id"]];f=r["native_row"].split("|")
                n=int(c["n_hex"],16); assert r["n_hex"]==c["n_hex"]
                queue.validate(f,c["factors"],int(c["max_exponent"]),n,"tifa")
                assert math.prod(int(p,16)**int(e) for p,e in (v.split("^") for v in f[8].split(",")))==n
                calls+=int(f[7]); backup+=int(f[14])
            assert int(w["a4_calls"])==calls and int(w["fallbacks"])==backup
            assert sum(int(r["os_peak_bytes"]) for r in ws)==int(w["worker_peak_sum_bytes"])
            assert all(r["exit"]=="0" and not r["stderr"] for r in ws)
            all_a4+=calls;all_fallbacks+=backup;success+=len(rs)
        times[g,b,arm,k]=int(w["wall_ns"]) if w["status"]=="ok" else 0
    for g in BATCHES:
        size=len(plan["orders"][g][0])
        for arm in ARMS:
            for k in (1,2):
                groups=[r for r in waves if r["batch"]==g and r["arm"]==arm and int(r["workers"])==k]
                vals=[times[g,b,arm,k] for b in range(BLOCKS)]
                rates=[size*1e9/x for x in vals if x]
                summary.append(dict(batch=g,arm=arm,residents=k,inputs_per_wave=size,
                     valid=len(rates),median_per_second=median(rates) if len(rates)==BLOCKS else "NA",
                     median_wall_ms=median(vals)/1e6 if all(vals) else "NA",
                     max_sum_worker_peaks_MiB=max(int(r["worker_peak_sum_bytes"]) for r in groups)/1048576,
                     A4=sum(int(r["a4_calls"]) for r in groups),PARI_fallbacks=sum(int(r["fallbacks"]) for r in groups)))
        pairs=[(a,1,a,2) for a in ARMS]+[(a,k,d,k) for k in (1,2) for a,d in combinations(ARMS,2)]
        for a,k,d,l in pairs:
            vals=[times[g,b,a,k]/times[g,b,d,l] if times[g,b,a,k] and times[g,b,d,l] else 0 for b in range(BLOCKS)]
            ratios.append(dict(batch=g,reference=f"{a}-{k}",candidate=f"{d}-{l}",
                    median=median(vals) if all(vals) else "NA",low=min(vals) if all(vals) else "NA",
                    high=max(vals) if all(vals) else "NA",**{f"block{i}":v or "NA" for i,v in enumerate(vals)}))
    queue.save_rows(HERE/"parallel_summary.tsv",summary);queue.save_rows(HERE/"parallel_ratios.tsv",ratios)
    receipt=dict(waves=len(waves),wave_status=Counter(w["status"] for w in waves),workers=len(worker_rows),
                 verified_rows=success,A4=all_a4,PARI_fallbacks=all_fallbacks,
                 hashes={str(p):ident(p) for p in (PINS,WAVES,WORKERS,ROWS)})
    (HERE/"parallel_audit.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(receipt)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["freeze","check","run","analyze"])
    args=p.parse_args();cases,plan=design()
    if args.action=="freeze": queue.freeze(PINS,plan)
    else:
        assert json.loads(PINS.read_text())==plan
        if args.action=="run": execute(cases,plan)
        if args.action=="analyze": analyze(cases,plan)
