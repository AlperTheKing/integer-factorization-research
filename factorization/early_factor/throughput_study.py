"""Time matched complete services on identical fixed one- and two-resident queues."""
from collections import Counter,defaultdict
from itertools import combinations
import json
from math import prod
import os
from pathlib import Path
import random
from statistics import median
import sys
from unittest.mock import patch

from native_build import HERE,STAGES,OUT,DEST,ident
import queue_study as queue

SELECTION=HERE.parent/"siqs_selection"
ARM={
    "native_stock":(DEST/"driver",{"EARLY_FACTOR_MODE":"stock"}),
    "native_ecm":(DEST/"driver",{"EARLY_FACTOR_MODE":"ecm"}),
    "stride_off":(OUT/"early_stride/driver",{"FACTOR_STRIDE":"off"}),
    "stride_operand":(OUT/"early_stride/driver",{"FACTOR_STRIDE":"operand"}),
    "main_q9":(OUT/"siqs_selection_main/driver",{"SIQS_MAIN_Q9":"1"}),
}
DEFAULTS={"EARLY_FACTOR_MODE":"stock","FACTOR_STRIDE":"off","SIQS_MAIN_Q9":"0",
          "SIQS_MAIN_WORKERS":"1","SIQS_LEAF_THRESHOLD":"513","OMP_NUM_THREADS":"1"}
PIN=HERE/"throughput_pins.json"
WAVES=HERE/"throughput_waves.tsv"
WORKERS=HERE/"throughput_workers.tsv"
ROWS=HERE/"throughput_rows.tsv.gz"

def design():
    source=HERE/"inputs.tsv.gz"
    cases={r["id"]:r for r in queue.read_rows(source) if r["panel"] in ("u","v") and int(r["id"].split("-")[-1])<4}
    assert len(cases)==len({r["n_hex"] for r in cases.values()})==32
    distribution=Counter((r["panel"],r["bits"]) for r in cases.values())
    assert len(distribution)==8 and set(distribution.values())=={4}
    orders=[];schedules=[]
    for b in range(4):
        order=sorted(cases)
        random.Random(f"factor-early/parallel-inputs/{b}").shuffle(order)
        methods=list(ARM)
        random.Random(f"factor-early/parallel-arms/{b//2}").shuffle(methods)
        first=[(a,1+(j+b//2)%2) for j,a in enumerate(methods)]
        positions=first+[(a,3-k) for a,k in reversed(first)]
        schedules.append([list(x) for x in (positions if b%2==0 else reversed(positions))])
        orders.append(order)
    for b in (0,2):
        assert schedules[b]==list(reversed(schedules[b+1]))
    for cfg in ((a,k) for a in ARM for k in (1,2)):
        slots=[seq.index(list(cfg)) for seq in schedules]
        assert len(slots)==4 and sum(slots)==18
    deps={Path(__file__),Path(queue.__file__).resolve(),HERE/"population.json",source,HERE/"protocol.md",
          HERE/"native_check.json",HERE/"stride_check.json",SELECTION/"mainline_check.json",
          queue.A4,queue.RUST,queue.RESIDUAL}
    exes={p for p,env in ARM.values()}
    for receipt in [HERE/"native_build.json",HERE/"stride_build.json",SELECTION/"mainline_build.json"]:
        deps.add(receipt)
        for file,expected in json.loads(receipt.read_text())["sha256"].items():
            p=Path(file)
            if p in exes or p.suffix==".dylib":
                assert ident(p)==expected
                deps.add(p)
    assert exes<=deps
    return cases,dict(orders=orders,schedules=schedules,whole_wave_seconds=queue.LIMIT,
        arms={a:dict(executable=str(exe),env=DEFAULTS|override) for a,(exe,override) in ARM.items()},
        sha256={str(p):ident(p) for p in sorted(deps)})

def run(cases,plan):
    if any(p.exists() for p in (WAVES,WORKERS,ROWS)):raise RuntimeError("throughput data already present")
    waves=[];workers=[];rows=[]
    with patch.dict(queue.DRIVERS,{a:pair[0] for a,pair in ARM.items()},clear=True):
        for b,schedule in enumerate(plan["schedules"]):
            for slot,(arm,k) in enumerate(schedule):
                with patch.dict(os.environ,plan["arms"][arm]["env"]):
                    w,ws,rs=queue.run_wave(cases,plan["orders"][b],b,slot,arm,k)
                waves.append(w); workers.extend(ws);rows.extend(rs)
            print(b,Counter(r["status"] for r in waves),flush=True)
    for p,d in [(WAVES,waves),(WORKERS,workers),(ROWS,rows)]:queue.save_rows(p,d)

def compute(cases,plan):
    waves,workers,rows=map(queue.read_rows,(WAVES,WORKERS,ROWS))
    assert len(waves)==40
    def key(r):return int(r["block"]),int(r["slot"])
    wg=defaultdict(list);rg=defaultdict(list)
    for w in workers:wg[key(w)].append(w)
    for r in rows:rg[key(r)].append(r)
    times={};total=0;a4=0;fallback=0
    for wave in waves:
        b,slot=key(wave);arm,count=wave["arm"],int(wave["workers"])
        assert plan["schedules"][b][slot]==[arm,count] and (b,arm,count) not in times
        ws,rs=wg[b,slot],rg[b,slot];ids=plan["orders"][b]
        if wave["status"]=="ok":
            assert len(ws)==count and len(rs)==len(ids)==int(wave["completed"])
            assert all(w["exit"]=="0" and not w["stderr"] for w in ws)
            assert int(wave["worker_peak_sum_bytes"])==sum(int(w["os_peak_bytes"]) for w in ws)
            calls=0;fb=0
            for j,r in enumerate(sorted(rs,key=lambda r:int(r["position"]))):
                c=cases[ids[j]]
                assert r["status"]=="ok" and r["id"]==ids[j] and int(r["worker"])==j%count and r["n_hex"]==c["n_hex"]
                f=r["native_row"].split("|")
                n=int(c["n_hex"],16)
                queue.validate(f,c["factors"],int(c["max_exponent"]),n,"tifa")
                assert prod(int(p,16)**int(e) for p,e in (v.split("^") for v in f[8].split(",")))==n
                calls+=int(f[7]);fb+=int(f[14])
            assert calls==int(wave["a4_calls"]) and fb==int(wave["fallbacks"])
            a4+=calls;fallback+=fb;total+=len(rs)
        times[b,arm,count]=int(wave["wall_ns"]) if wave["status"]=="ok" else None
    summary=[];ratios=[]
    for arm in ARM:
        for k in (1,2):
            g=[w for w in waves if w["arm"]==arm and int(w["workers"])==k]
            t=[times[b,arm,k] for b in range(4)]
            summary.append(dict(arm=arm,residents=k,blocks=4,valid=sum(bool(x) for x in t),
                median_inputs_s=median(32e9/x for x in t) if all(t) else "NA",
                median_wall_ms=median(t)/1e6 if all(t) else "NA",
                max_sum_worker_peaks_MiB=max(int(w["worker_peak_sum_bytes"]) for w in g)/2**20,
                A4=sum(int(w["a4_calls"]) for w in g),PARI_fallbacks=sum(int(w["fallbacks"]) for w in g)))
    pairs=[(a,1,a,2) for a in ARM]+[(a,k,c,k) for k in (1,2) for a,c in combinations(ARM,2)]
    for a,k,c,l in pairs:
        rr=[times[b,a,k]/times[b,c,l] if times[b,a,k] and times[b,c,l] else None for b in range(4)]
        ratios.append(dict(reference=f"{a}-{k}",candidate=f"{c}-{l}",median=median(rr) if all(rr) else "NA",
             low=min(rr) if all(rr) else "NA",high=max(rr) if all(rr) else "NA",**{f"block{b}":v or "NA" for b,v in enumerate(rr)}))
    queue.save_rows(HERE/"throughput_summary.tsv",summary);queue.save_rows(HERE/"throughput_ratios.tsv",ratios)
    audit=dict(waves=len(waves),status=Counter(w["status"] for w in waves),residents=len(workers),
               verified_outputs=total,A4=a4,PARI_fallbacks=fallback,sha256={str(p):ident(p) for p in (PIN,WAVES,WORKERS,ROWS)})
    (HERE/"throughput_audit.json").write_text(json.dumps(audit,indent=2)+"\n")
    print(audit)

if __name__=="__main__":
    action=sys.argv[1];cases,plan=design()
    if action=="freeze":
        queue.freeze(PIN,plan)
    else:
        assert json.loads(PIN.read_text())==plan
        if action=="run":run(cases,plan)
        elif action=="analyze":compute(cases,plan)
        else:assert action=="check"
