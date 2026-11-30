"""Matched coarse SIQS clocks on the two labelled panels of unconditional integers."""
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
import json
import os
import random
import subprocess

from build import HERE,DISPATCH,BINARY,PROFILE,PHASES,TAGS,ident
from tifa_run import inputs
from ordinary import SEEDS,WIDTHS,freeze,read_rows,save_rows
from tifa_check import validate
from bench import A4,RUST,RESIDUAL

ROUNDS=5


def schedule(panel):
    schedule=[]
    ids=sorted(inputs(panel))
    first={i:random.Random(f"ks-arm/{panel}/{i}").randrange(2) for i in ids}
    for rot in range(ROUNDS):
        order=ids[:]
        random.Random(f"ks-order/{SEEDS[panel]}/{rot}").shuffle(order)
        for i in order:
            arms=("stock","diagnostic") if (first[i]+rot)%2==0 else ("diagnostic","stock")
            schedule.extend((rot,i,m) for m in arms)
    return schedule


def previous(panel):
    raw=[r for r in read_rows(DISPATCH/f"tifa_{panel}_profile_calls.tsv.gz") if r["arm"]=="profile"]
    assert len(raw)==96
    snap={}
    stages="tdiv prime power word mont_pm1 mont_ecm siqs".split()
    for r in raw:
        flags=tuple(s for s in stages if int(r[s+"_calls"]))
        assert r["id"] not in snap or snap[r["id"]]==flags
        snap[r["id"]]=flags
    return snap


def design():
    files=[HERE/"measure.py",HERE/"build.json",HERE/"stages.h",BINARY,PROFILE,RUST,A4,RESIDUAL,
           DISPATCH/"tifa_profile_design.json",DISPATCH/"tifa_profile_audit.json"]
    for p in SEEDS:
        files.extend([DISPATCH/f"{p}_inputs.tsv.gz",DISPATCH/f"tifa_{p}_profile_calls.tsv.gz"])
    return dict(rounds=ROUNDS,panel_seeds=SEEDS,sha256={str(p):ident(p) for p in files},
                schedule={p:sha256(json.dumps(schedule(p)).encode()).hexdigest() for p in SEEDS},
                deadline_seconds_including_startup=6,bootstrap=5000)


def run(panel):
    cases=inputs(panel)
    prev=previous(panel)
    raw=[]
    for rot,i,arm in schedule(panel):
        c=cases[i]
        n=int(c["n_hex"],16)
        status=dict(panel=panel,id=i,rotation=rot,arm=arm,bits=c["bits"],status="",error="",
                    native_ns="",factor_ns="",a4_ns="",a4_calls="",fallbacks="",digest="",
                    operands="",previous_route=",".join(prev[i]),outside_ns="")
        status.update({s+field:"" for s in PHASES for field in ("_ns","_events")})
        status.update({s+"_tag":"" for s in TAGS})
        env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL),PROBE_ROTATION_SEED=str(SEEDS[panel]+5689*rot))
        try:
            proc=subprocess.run([str(PROFILE if arm=="diagnostic" else BINARY),"tifafull","1",str(RUST),str(A4)],
                env=env,input=f"3\n{n:x}\n",capture_output=True,text=True,timeout=6,check=True)
            setup,warm,scored,rss=proc.stdout.splitlines()
            assert setup.startswith("setup\t") and rss.startswith("rss\t")
            validate(warm.split("\t")[:15],"3^1",1,3,"tifa")
            r=scored.split("\t")
            validate(r[:15],c["factors"],int(c["max_exponent"]),n,"tifa")
            diagnostic=arm=="diagnostic"
            assert len(r)==15+(len(PHASES)+len(TAGS)+1 if diagnostic else 0)
            status.update(native_ns=int(r[1]),factor_ns=int(r[4]),a4_ns=int(r[5]),a4_calls=int(r[7]),
                          fallbacks=int(r[14]),digest=sha256(r[8].encode()).hexdigest())
            if diagnostic:
                active=0
                for j,stage in enumerate(PHASES,15):
                    events,ns=map(int,r[j].split(","))
                    assert min(events,ns)>=0 and (events or not ns)
                    status[stage+"_events"],status[stage+"_ns"]=events,ns
                    active+=ns
                for j,tag in enumerate(TAGS,15+len(PHASES)):
                    status[tag+"_tag"]=int(r[j])
                operands=[int(h,16) for h in r[-1].split(",") if h]
                assert all(1<x<=n and n%x==0 for x in operands)
                assert bool(operands)==("siqs" in prev[i]) and active<=status["factor_ns"] and not status["threaded_tag"]
                assert status["serial_tag"]==status["solve_tag"] and status["call_events"]==len(operands)+status["solve_tag"]
                status.update(operands=r[-1],outside_ns=status["native_ns"]-active)
            status["status"]="ok"
        except (ValueError,AssertionError,subprocess.SubprocessError) as e:
            status.update(status="failed",error=f"{type(e).__name__} {e}"[:160])
        raw.append(status)
    save_rows(HERE/f"{panel}_internal_calls.tsv.gz",raw)
    assert all(r["status"]=="ok" for r in raw),Counter(r["error"] for r in raw if r["status"]!="ok")


def analyze():
    cases={}
    grouped=defaultdict(list)
    for panel in SEEDS:
        cases.update(inputs(panel))
        rows=read_rows(HERE/f"{panel}_internal_calls.tsv.gz")
        assert len(rows)==320
        for r,want in zip(rows,schedule(panel),strict=True):
            i,m=r["id"],r["arm"]
            assert (int(r["rotation"]),i,m)==want and r["status"]=="ok"
            assert r["digest"]==sha256(cases[i]["factors"].encode()).hexdigest()
            grouped[i,m].append(r)
    middle={(i,m):sorted(rows,key=lambda r:int(r["native_ns"]))[ROUNDS//2] for (i,m),rows in grouped.items()}
    evidence=[]
    for i,c in cases.items():
        prof=middle[i,"diagnostic"]
        variants={tuple(r[k] for k in ("operands",*[s+"_events" for s in PHASES],*[t+"_tag" for t in TAGS]))
                  for r in grouped[i,"diagnostic"]}
        n=int(c["n_hex"],16)
        qs=[int(x,16) for x in prof["operands"].split(",") if x]
        evidence.append(dict(id=i,bits=n.bit_length(),previous_route=prof["previous_route"],siqs_calls=len(qs),
                             proper_cofactors=sum(x<n for x in qs),operand_bits=",".join(str(x.bit_length()) for x in qs),
                             traced_variants=len(variants),**{tag:int(prof[tag+"_tag"]) for tag in TAGS}))
    save_rows(HERE/"case_routes.tsv",evidence)
    budgets=[]; calibration=[]
    for panel in (*SEEDS,"pooled"):
        ids=[i for i in sorted(cases) if panel=="pooled" or i.startswith(panel+"-")]
        prof=[middle[i,"diagnostic"] for i in ids]
        stock=[middle[i,"stock"] for i in ids]
        total=sum(int(r["native_ns"]) for r in prof)
        outside=sum(int(r["outside_ns"]) for r in prof)
        q=total-outside
        savings={}
        aggregates={s:[s] for s in PHASES}
        aggregates.update(fill_scan=["fill","scan"],collection=["collect","fill","scan","values","smooth"],
                          total_siqs=PHASES)
        for name,parts in aggregates.items():
            elapsed=sum(int(r[s+"_ns"]) for r in prof for s in parts)
            frac=elapsed/total
            budgets.append(dict(panel=panel,stage=name,ms_per_request=round(elapsed/len(ids)/1e6,6),
                             share_all=round(frac,8),share_siqs=round(elapsed/q,8),twofold=round(1/(1-frac/2),6),
                             free=round(1/(1-frac),6)))
        assert sum(sum(int(r[s+"_ns"]) for s in PHASES) for r in prof)==q
        st=sum(int(r["native_ns"]) for r in stock)
        strata=[[i for i in ids if i.startswith(p+"-") and int(cases[i]["bits"])==w]
                for p in SEEDS for w in WIDTHS]
        rng=random.Random("siqs-inside/calibration/"+panel)
        boots=[]
        for _ in range(5000):
            draw=[rng.choice(g) for g in strata for _ in g]
            boots.append(sum(int(middle[i,"diagnostic"]["native_ns"]) for i in draw) /
                         sum(int(middle[i,"stock"]["native_ns"]) for i in draw))
        boots.sort()
        calibration.append(dict(panel=panel,n=len(ids),stock_ms=round(st/len(ids)/1e6,6),
            diagnostic_ms=round(total/len(ids)/1e6,6),ratio=round(total/st,6),low95=round(boots[124],6),high95=round(boots[4874],6)))
    save_rows(HERE/"internal_budget.tsv",budgets)
    save_rows(HERE/"calibration.tsv",calibration)
    all_rows=[r for g in grouped.values() for r in g]
    qs=[x for x in evidence if x["siqs_calls"]]
    receipt=dict(validated_outputs=len(all_rows),A4=sum(int(r["a4_calls"]) for r in all_rows),
        fallbacks=sum(int(r["fallbacks"]) for r in all_rows),siqs_inputs=len(qs),
        siqs_calls=sum(x["siqs_calls"] for x in qs),proper_cofactors=sum(x["proper_cofactors"] for x in qs),
        one_trace=sum(x["traced_variants"]==1 for x in evidence),tags={t:sum(x[t] for x in qs) for t in TAGS})
    freeze(HERE/"internal_audit.json",receipt)
    print(receipt,calibration,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("design","run","analyze"))
    action=parser.parse_args().action
    machine=HERE/"design.json"
    if action=="design":freeze(machine,design())
    else:
        assert json.loads(machine.read_text())==design()
        if action=="run":
            for p in SEEDS:
                run(p)
        analyze()
