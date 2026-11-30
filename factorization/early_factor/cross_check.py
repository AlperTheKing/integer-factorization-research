"""Confirm the four complete paths and a real no-split fallback before benchmarking."""
from collections import Counter
import csv
import json
from math import prod
import os
import subprocess
from cross_build import HERE,STAGES,SELECT,DEST,ident
from native_check import A4,RUST,RESIDUAL,read_rows,validate

def test(case,mode,end,exe):
    env=dict(os.environ,EARLY_FACTOR_MODE=mode,EARLY_TERMINAL=end,
             RESIDUE_LIB=str(RESIDUAL),PROBE_ROTATION_SEED="592811")
    p=subprocess.run([str(exe),"tifafull","1",str(RUST),str(A4)],env=env,
        text=True,input="3\n"+case["n_hex"]+"\n",capture_output=True,check=True,timeout=15)
    setup,warm,line,rss=p.stdout.splitlines()
    assert setup.startswith("setup\t") and rss.startswith("rss\t")
    w=warm.split("\t"); f=line.split("\t")
    n=int(case["n_hex"],16)
    validate(w,"3^1",1,3,"tifa");validate(f,case["factors"],int(case["max_exponent"]),n,"tifa")
    assert len(f)==15 and int(f[14])==0
    assert prod(int(a,16)**int(b) for a,b in (s.split("^") for s in f[8].split(",")))==n
    early=[];providers=[];term=[]
    for line in p.stderr.splitlines():
        a=line.split("\t")
        assert exe.name!="driver"
        if a[0]=="EARLY":
            _,kind,m,stage,tries,g=a
            m=int(m,16)
            assert n%m==0 and m>1
            assert int(kind)==(0 if mode=="stock" else 3)
            if g!="-":
                d=int(g,16);assert m%d==0 and 1<d<m
            early.append([hex(m)[2:],stage,int(tries),g])
        elif a[0]=="MAINLEAF":
            _,bits,kind,worker,m=a
            v=int(m,16);assert n%v==0 and int(bits)==v.bit_length() and worker=="1"
            assert kind==("Q" if 198<=v.bit_length()<=206 else "M") and end=="q9"
            providers.append([m,kind])
        else:
            assert a[0]=="CROSS" and n%int(a[1],16)==0
            assert a[2] in (["paired"] if end=="paired" else ["external","fallback"])
            term.append(a[1:])
    return dict(id=case["id"],mode=mode,terminal=end,service=exe.name,
                A4=int(f[7]),fallbacks=int(f[14]),early=early,providers=providers,outcomes=term)

def main():
    old=read_rows(STAGES/"confirmation_inputs.tsv.gz")
    cases=[r for r in old if r["id"] in ("o-192-0","o-192-1","o-192-7")]
    hist=HERE.parent/"reference104/family_yield/transfer_inputs.tsv"
    with hist.open() as f:
        h=next(r for r in csv.DictReader(f,delimiter="\t") if r["bits"]=="198" and r["group"]=="balanced")
    big=dict(id="balanced198",n_hex=h["n_hex"],max_exponent="1",
             factors=",".join(x+"^1" for x in sorted((h["p_hex"],h["q_hex"]),key=lambda s:int(s,16))))
    cases.append(big)
    rows=[test(c,m,t,DEST/"checked") for c in cases for m in ("stock","ecm") for t in ("paired","q9")]
    rows+=[test(c,"ecm","q9",DEST/"driver") for c in cases]
    rows+=[test(big,"stock","q9",DEST/"nosplit")]
    recover=rows[-1]
    assert recover["outcomes"] and all(e=="fallback" for _,e in recover["outcomes"])
    stage=Counter(e[1] for r in rows for e in r["early"])
    providers={p for r in rows if r["service"]=="checked" for _,p in r["providers"]}
    assert providers=={"Q","M"} and all(stage[a] for a in ("ecm","pm1","miss"))
    for m in ("stock","ecm"):
        for c in cases:
            fixed=[r for r in rows if r["mode"]==m and r["id"]==c["id"] and r["service"]=="checked"]
            assert len(fixed)==2 and fixed[0]["early"]==fixed[1]["early"]
            assert not any(t=="fallback" for r in fixed for _,t in r["outcomes"])
    for bad in ({"EARLY_TERMINAL":"bad"},{"EARLY_FACTOR_MODE":"pm1"}):
        e=dict(os.environ,RESIDUE_LIB=str(RESIDUAL),EARLY_TERMINAL="paired",EARLY_FACTOR_MODE="stock")|bad
        r=subprocess.run([str(DEST/"driver"),"tifafull","1",str(RUST),str(A4)],env=e,input="",text=True,capture_output=True)
        assert r.returncode==2
    result=dict(requests=len(rows),A4=sum(r["A4"] for r in rows),PARI_fallbacks=sum(r["fallbacks"] for r in rows),
                provider_tags=sorted(providers),forced_paired_recoveries=len(recover["outcomes"]),
                sha256={str(p):ident(p) for p in (HERE/"cross_build.json",hist,STAGES/"confirmation_inputs.tsv.gz",A4,Path(__file__))},
                rows=rows)
    (HERE/"cross_check.json").write_text(json.dumps(result,indent=2)+"\n")
    print(len(rows),result["A4"],stage,providers)

from pathlib import Path
if __name__=="__main__":main()
