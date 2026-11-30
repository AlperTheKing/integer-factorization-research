"""Matched stock/diagnostic wall calibration and exclusive stage attribution on uniform K/L."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
import random
from statistics import mean, median
import subprocess

from bench import A4, RESIDUAL, RUST
from ordinary import HERE, SEEDS, WIDTHS, freeze, read_rows, save_rows
from tifa_build import BINARY, ident
from tifa_check import validate
from tifa_profile_build import PROFILE, STAGES
from tifa_run import inputs


def schedule(panel):
    rows = []
    for rot in range(3):
        pairs = sorted(inputs(panel))
        rng = random.Random(f"dispatch-stage-diagnostic/{SEEDS[panel]}/{rot}")
        rng.shuffle(pairs)
        for i in pairs:
            arms = ["stock","profile"]
            rng.shuffle(arms)
            rows.extend((rot,i,m) for m in arms)
    return rows


def design():
    files = [BINARY,PROFILE,HERE/"tifa_profile.py",HERE/"tifa_profile_build.json",
             HERE/"tifa_pins.json",HERE/"tifa_audit.json",RUST,A4,RESIDUAL]
    return dict(sha256={str(f):ident(f) for f in files},stages=STAGES,
                schedule_sha={p:sha256(json.dumps(schedule(p)).encode()).hexdigest() for p in SEEDS})


def run(panel):
    cases = inputs(panel)
    out = []
    for rot,i,arm in schedule(panel):
        case = cases[i]
        row = dict(id=i,rotation=rot,arm=arm,bits=case["bits"],status="",error="",native_ns="",factor_ns="",a4_ns="",
                   service_other_ns="",a4_calls="",digest="",fallbacks="")
        for stage in STAGES:
            row[stage+"_calls"] = row[stage+"_ns"] = ""
        n = int(case["n_hex"],16)
        env = dict(os.environ,RESIDUE_LIB=str(RESIDUAL),PROBE_ROTATION_SEED=str(SEEDS[panel]+5689*rot))
        exe = BINARY if arm == "stock" else PROFILE
        try:
            proc = subprocess.run([str(exe),"tifafull","1",str(RUST),str(A4)],input=f"3\n{n:x}\n",
                                  text=True,capture_output=True,env=env,timeout=6,check=True)
            setup,warm,raw,rss = proc.stdout.splitlines()
            assert setup.startswith("setup\t") and rss.startswith("rss\t")
            validate(warm.split("\t")[:15],"3^1",1,3,"tifa")
            r = raw.split("\t")
            validate(r[:15],case["factors"],int(case["max_exponent"]),n,"tifa")
            assert len(r) == 15 + (len(STAGES) if arm == "profile" else 0)
            row.update(native_ns=int(r[1]),factor_ns=int(r[4]),a4_ns=int(r[5]),a4_calls=int(r[7]),
                       digest=sha256(r[8].encode()).hexdigest(),fallbacks=int(r[14]))
            if arm == "profile":
                total = 0
                for stage,value in zip(STAGES,r[15:],strict=True):
                    entries,ns = map(int,value.split(","))
                    assert entries >= 0 and ns >= 0 and (entries > 0 or ns == 0)
                    row[stage+"_calls"], row[stage+"_ns"] = entries,ns
                    total += ns
                assert row["dispatch_calls"] >= 1 and total <= row["factor_ns"] and row["factor_ns"]+row["a4_ns"] <= row["native_ns"]
                row["service_other_ns"] = row["native_ns"] - total - row["a4_ns"]
            row["status"]="ok"
        except (ValueError,AssertionError,subprocess.SubprocessError) as exc:
            row.update(status="failed",error=f"{type(exc).__name__} {exc}"[:160])
        out.append(row)
    save_rows(HERE/f"tifa_{panel}_profile_calls.tsv.gz",out)
    assert all(r["status"]=="ok" for r in out),Counter(r["error"] for r in out if r["status"]!="ok")


def summarize(panel):
    raw=read_rows(HERE/f"tifa_{panel}_profile_calls.tsv.gz")
    cases=inputs(panel)
    assert len(raw)==192
    grouped=defaultdict(list)
    for row,expected in zip(raw,schedule(panel),strict=True):
        i,m=row["id"],row["arm"]
        assert (int(row["rotation"]),i,m)==expected and row["status"]=="ok"
        assert row["digest"]==sha256(cases[i]["factors"].encode()).hexdigest()
        grouped[i,m].append(row)
    selected={(i,m):sorted(rows,key=lambda r:int(r["native_ns"]))[1] for (i,m),rows in grouped.items()}
    assert len(selected)==64
    secs = lambda rows,field: sum(int(row[field]) for row in rows)/1e9
    prof = [selected[i,"profile"] for i in cases]
    stock = [selected[i,"stock"] for i in cases]
    d = secs(prof,"native_ns")
    s = secs(stock,"native_ns")
    budget = []
    for phase in (*STAGES,"a4","service_other"):
        span=secs(prof,phase+"_ns")
        counted=phase in STAGES
        budget.append(dict(phase=phase,ms_per_input=round(span*1000/len(cases),6),share=round(span/d,8),
                           inputs=sum(int(r[phase+"_calls"])>0 for r in prof) if counted else "",
                           calls=sum(int(r[phase+"_calls"]) for r in prof) if counted else ""))
    save_rows(HERE/f"tifa_{panel}_profile_budget.tsv",budget)
    assert abs(sum(x["share"] for x in budget)-1)<1e-6
    rng=random.Random(f"paired-profile-check/{panel}")
    strata=[[i for i in cases if int(cases[i]["bits"])==w] for w in WIDTHS]
    boot=[]
    for _ in range(5000):
        choice=[rng.choice(g) for g in strata for _ in g]
        boot.append(sum(int(selected[i,"profile"]["native_ns"]) for i in choice) /
                    sum(int(selected[i,"stock"]["native_ns"]) for i in choice))
    boot.sort()
    q=secs(prof,"siqs_ns")
    qsids=[r for r in prof if int(r["siqs_calls"])]
    stable=sum(len({tuple(r[k+"_calls"] for k in STAGES) for r in grouped[i,"profile"]})==1 for i in cases)
    return dict(profile_ms=d*1000/32,stock_ms=s*1000/32,profile_over_stock=d/s,
                calibration_lo95=boot[124],calibration_hi95=boot[4874],siqs_share=q/d,
                fixed_trace_bound=d/(d-q),fixed_trace_2x_siqs=d/(d-q/2),
                siqs_inputs=len(qsids),siqs_share_on_inputs_with_siqs=q/secs(qsids,"native_ns") if qsids else 0,
                stable_stage_counts_inputs=stable,total_a4=sum(int(r["a4_calls"]) for r in raw),
                fallbacks=sum(int(r["fallbacks"]) for r in raw),validated_outputs=len(raw))


if __name__=="__main__":
    import sys
    pins=HERE/"tifa_profile_design.json"
    if sys.argv[1:] == ["design"]:
        freeze(pins,design())
    else:
        assert not sys.argv[1:] and json.loads(pins.read_text())==design()
        assert (HERE/"ordinary_flint_audit.json").stat().st_size
        for panel in SEEDS:
            run(panel)
        result={p:summarize(p) for p in SEEDS}
        freeze(HERE/"tifa_profile_audit.json",result)
        print(json.dumps(result,indent=2))
