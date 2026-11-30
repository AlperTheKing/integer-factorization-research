"""One shared candidate stream, independent first-productive endpoints for fixed size gates."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from itertools import groupby
import json
from math import gcd,prod
from pathlib import Path

from norm_online import (ARCH,GRID,HERE,SquareRoots,archived_streams,candidate_points,configured_base,
                         decode,is_prime,over_base,row_key,sum_factors)

GATES=("B","32","36","40","44","48","all")
HEIGHTS=(1,4)
PINS=HERE/"gate_design.json"
FIELDS=("generated","passed","screens","certified","smooth","accepted")


def sig(path):
    return sha256(path.read_bytes()).hexdigest()


def write(name,records):
    with (HERE/name).open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]),delimiter="\t",lineterminator="\n")
        w.writeheader(); w.writerows(records)


def split_key(n,k):
    return sha256(f"norm-gate-split/v1/{n}/{k}".encode()).hexdigest()


def design():
    reference=json.loads((HERE/"norm_online.json").read_text())
    assert sig(ARCH)==reference["archive_sha256"] and sig(GRID)==reference["configuration_sha256"]
    keys=sorted(((r["n_hex"],r["k"]) for r in reference["streams"]),key=lambda key:split_key(*key))
    assert len(keys)==16 and len(set(keys))==16
    files=(ARCH,GRID,Path(__file__),HERE/"gate_protocol.md",HERE/"norm_online.py",HERE/"norm_pairs.py",HERE/"norm_online.json")
    return dict(heights=HEIGHTS,gates=GATES,development=keys[:8],evaluation=keys[8:],
                sha256={str(p):sig(p) for p in files})


def factored_certificate(q,base):
    rem=abs(q); out={-1:1} if q<0 else {}
    for p in base:
        if rem==1: break
        e=0
        while rem%p==0:
            rem//=p; e+=1
        if e: out[p]=e
    assert rem==1
    return out


def replay(n,k,rows,reference,split):
    D=n*k; base=configured_base(n,k); B=base[-1]; Z=prod(base)
    cols=[-1,*base]; idx={p:i for i,p in enumerate(cols)}
    projections={(h,g):(SquareRoots(n,cols),set(),Counter()) for h in HEIGHTS for g in GATES}
    native_only=SquareRoots(n,cols); natural=set(); first={}; stops={}
    for pos,block in groupby(rows,lambda row:int(row["positions"])):
        for row in block:
            v=int(row["raw_u"]); r=int(row["residual"]); f=decode(row["base_factors"])
            assert v*v-D==r*prod(p**e for p,e in f.items())
            if r==1:
                assert row["action"]=="full"
                key=row_key(n,v,f,idx)
            elif r in first:
                other,other_f=first[r]
                if abs(v)==abs(other):
                    assert row["action"]=="duplicate"
                    continue
                assert row["action"]=="match"
                key=row_key(n,v*other*pow(r,-1,n)%n,sum_factors(f,other_f),idx)
            else:
                assert row["action"]=="insert"
                first[r]=v,f
                if not is_prime(r) or gcd(r,2*D)!=1: continue
                inv=pow(r,-1,n)
                for x,y,q in candidate_points(D,v,r,4):
                    assert gcd(x,y)==1
                    # The independent reference computes membership once,
                    # allowing the unrestricted control to price every cutoff.
                    aq=abs(q); bits=aq.bit_length()
                    factors=(factored_certificate(q,base) if 0<aq<=B else over_base(q,base,Z))
                    key=None if factors is None or gcd(x,n)!=1 else row_key(n,v*x*inv%n,sum_factors(f,factors),idx)
                    for (h,g),(system,seen,c) in projections.items():
                        if y>h: continue
                        c["generated"]+=1
                        if not aq or (g=="B" and aq>B) or (g not in ("B","all") and bits>int(g)): continue
                        c["passed"]+=1
                        c["certified" if aq<=B else "screens"]+=1
                        if key is not None:
                            c["smooth"]+=1
                            if key not in seen:
                                seen.add(key); c["accepted"]+=1; system.add(key,pos)
                continue
            if key not in natural:
                natural.add(key); native_only.add(key,pos)
            for system,seen,c in projections.values():
                if key not in seen:
                    seen.add(key); system.add(key,pos)
        for arm,(system,seen,c) in projections.items():
            if arm not in stops and system.position is not None:
                assert system.position==pos
                stops[arm]=(pos,c.copy())
    assert native_only.position==reference["modes"]["0"]["through_first"]["position"]
    out=[]
    for (h,g),(system,seen,c) in projections.items():
        pos,start=stops[h,g]
        target=reference["modes"][str(h)]; full=target["full"]; first_ref=target["through_first"]
        baseline=first_ref["position"]
        assert baseline<=pos<=native_only.position
        if g=="all":
            assert (pos,start["generated"])==(baseline,first_ref["tested"])
            assert (c["generated"],c["accepted"])==(full["tested"],full.get("accepted",0))
        out.append(dict(split=split,n_hex=f"{n:x}",k=k,B=B,height=h,gate=g,native_position=native_only.position,
            unrestricted_position=baseline,position=pos,
            **{stage+"_"+field:counts[field] for stage,counts in (("first",start),("full",c)) for field in FIELDS}))
    return out


def summarize(detail):
    selected={}
    for h in HEIGHTS:
        for g in GATES:
            src=[r for r in detail if (r["split"],r["height"],r["gate"])==("development",h,g)]
            assert len(src)==8
            if all(r["position"]==r["unrestricted_position"] for r in src):
                selected[h]=g
                break
    out=[]
    for split in ("development","evaluation","all"):
        for h in HEIGHTS:
            all_data=[r for r in detail if r["height"]==h and (split=="all" or r["split"]==split)]
            un=[r for r in all_data if r["gate"]=="all"]
            for g in GATES:
                ss=[r for r in all_data if r["gate"]==g]
                tot=lambda field:sum(r[field] for r in ss)
                entire=lambda field:sum(r[field] for r in un)
                native=tot("native_position"); pos=tot("position"); best=tot("unrestricted_position")
                result=dict(split=split,height=h,gate=g,chosen_from_development=g==selected[h],streams=len(ss),
                    native_position=native,unrestricted_position=best,position=pos,
                    native_earlier=sum(r["position"]<r["native_position"] for r in ss),
                    same_as_unrestricted=sum(r["position"]==r["unrestricted_position"] for r in ss),
                    native_work_saved_fraction=(native-pos)/native,
                    unrestricted_work_saving_retained=(native-pos)/(native-best) if native>best else 1,
                    **{stage+"_"+field:tot(stage+"_"+field) for stage in ("first","full") for field in FIELDS})
                for st in ("first","full"):
                    result[st+"_screen_fraction_of_unrestricted"]=tot(st+"_screens")/entire(st+"_screens")
                result["full_smooth_loss_fraction"]=1-tot("full_smooth")/entire("full_smooth")
                result["full_point_reject_fraction"]=1-tot("full_passed")/tot("full_generated")
                out.append(result)
    write("gate_summary.tsv",out)
    return selected


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("action",choices=("freeze","replay"))
    act=p.parse_args().action
    frozen=json.loads(json.dumps(design()))
    if act=="freeze":
        if PINS.exists(): assert json.loads(PINS.read_text())==frozen
        else: PINS.write_text(json.dumps(frozen,indent=2)+"\n")
    else:
        assert json.loads(PINS.read_text())==frozen
        reference={(r["n_hex"],r["k"]):r for r in json.loads((HERE/"norm_online.json").read_text())["streams"]}
        all_rows=[]
        for (n,k),rows in archived_streams():
            key=(f"{n:x}",k)
            split="development" if list(key) in frozen["development"] else "evaluation"
            all_rows+=replay(n,k,rows,reference[key],split)
        assert len(all_rows)==16*len(GATES)*len(HEIGHTS)
        write("gate_streams.tsv",all_rows)
        selected=summarize(all_rows)
        print("Selected gates at H=1,4",selected,flush=True)
