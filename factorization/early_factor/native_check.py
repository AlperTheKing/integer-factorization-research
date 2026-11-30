"""Audit the application entry point, divisor reuse and equal finite curve levels."""
from collections import Counter
from math import prod,gcd
import json
import os
from pathlib import Path
import subprocess
import sys

from native_build import HERE,DEST,STAGES,ident
from bench import A4,RESIDUAL,RUST
from ordinary import read_rows
from tifa_check import validate

MODES=("stock","skip","pm1","ecm")

def check(case,exe,mode):
    n=int(case["n_hex"],16)
    env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL),PROBE_ROTATION_SEED="592811")
    if mode is None: env.pop("EARLY_FACTOR_MODE",None)
    else:env["EARLY_FACTOR_MODE"]=mode
    p=subprocess.run([str(exe),"tifafull","1",str(RUST),str(A4)],input="3\n"+case["n_hex"]+"\n",
        env=env,text=True,capture_output=True,timeout=12,check=True)
    setup,small,whole,rss=p.stdout.splitlines()
    assert setup.startswith("setup\t") and rss.startswith("rss\t")
    validate(small.split("\t"),"3^1",1,3,"tifa")
    out=whole.split("\t")
    validate(out,case["factors"],int(case["max_exponent"]),n,"tifa")
    assert not int(out[14])
    fac=[(int(p,16),int(e)) for p,e in (z.split("^") for z in out[8].split(","))] if out[8] else []
    assert prod(p**e for p,e in fac)==n
    events=[]
    for line in p.stderr.splitlines():
        mark,policy,operand,stage,count,divisor=line.split("\t")
        assert exe.name=="checked" and mark=="EARLY"
        m=int(operand,16)
        assert n%m==0 and m>1
        assert int(policy)==MODES.index(mode or "stock") if 65<=m.bit_length()<=256 else int(policy)==0
        if divisor!="-":
            f=int(divisor,16)
            assert 1<f<m and m%f==0 and stage in ("pm1","ecm")
        else:assert stage in ("miss","skipped")
        assert stage!="skipped" or policy=="1"
        assert stage!="pm1" or int(count)==0
        events.append(dict(n_hex=operand,provider=int(policy),stage=stage,curves=int(count),divisor=divisor))
    return dict(id=case["id"],mode=mode,service=exe.name,A4=int(out[7]),events=events)

def main():
    old=read_rows(STAGES/"confirmation_inputs.tsv.gz")
    chosen=[r for r in old if r["id"] in {f"o-192-{i}" for i in range(8)}]
    toy=[{},{2:5,3:2},{65537:5},{65537:2,1009:2}]
    for i,f in enumerate(toy):
        chosen.append(dict(id=f"small-{i}",n_hex=f"{prod(p**e for p,e in f.items()):x}",
            max_exponent=gcd(*f.values()) if f else 1,
            factors=",".join(f"{p:x}^{e}" for p,e in sorted(f.items()))))
    rows=[check(c,DEST/"checked",m) for c in chosen for m in MODES]
    rows.extend(check(chosen[0],DEST/"driver",m) for m in (None,*MODES))
    states=Counter((r["mode"],e["stage"]) for r in rows for e in r["events"])
    for m,stage in [("skip","skipped"),("stock","pm1"),("pm1","pm1"),("ecm","pm1"),
                    ("ecm","ecm"),("stock","ecm"),("ecm","miss"),("stock","miss")]:
        assert states[m,stage],(m,stage,states)
    # If both independent families fail on the same cofactor, both exhaustive schedules used
    # exactly the upstream finite curve budget. At successes an arm can stop early.
    events={(r["id"],r["mode"],e["n_hex"]):e for r in rows for e in r["events"]}
    common=0;pm1=0
    for (i,m,n),e in events.items():
        if m!="stock":continue
        for other in ("pm1","ecm"):
            o=events.get((i,other,n))
            if o:
                assert (e["stage"]=="pm1")== (o["stage"]=="pm1")
                if e["stage"]=="pm1":
                    assert e["divisor"]==o["divisor"]
                    pm1+=1
        o=events.get((i,"ecm",n))
        if o and e["stage"]=="miss" and o["stage"]=="miss":
            assert e["curves"]==o["curves"]
            common+=1
    assert common and pm1
    env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL),EARLY_FACTOR_MODE="bad")
    p=subprocess.run([str(DEST/"driver"),"tifafull","1",str(RUST),str(A4)],env=env,
                     input="",text=True,capture_output=True)
    assert p.returncode==2 and "EARLY_FACTOR_MODE accepts" in p.stderr
    output=dict(count=len(rows),total_A4=sum(r["A4"] for r in rows),fallbacks=0,shared_miss_budgets=common,
        shared_pm1_hits=pm1,sha256={str(p):ident(p) for p in (Path(__file__),HERE/"native_build.json",
        A4,RESIDUAL,RUST,DEST/"checked",DEST/"driver",STAGES/"confirmation_inputs.tsv.gz")},rows=rows)
    (HERE/"native_check.json").write_text(json.dumps(output,indent=2)+"\n")
    print(output["count"],output["total_A4"],dict(states),"shared budgets",common)

if __name__=="__main__":main()
