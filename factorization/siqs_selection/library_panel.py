"""Independent full-front-end comparison with proper per-process Msieve scratch."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import random
from statistics import mean, median
import sys
import tempfile

from challenge_panel import HERE, STAGES, read_rows, save_rows, freeze
import compare
import ordinary_flint as lib

LIMIT=12_000_000_000
ARMS=("crossover","msieve","flint","pari")
PATHS={"crossover":compare.STOCK.parent/"siqs_selection/driver",
       "msieve":compare.STOCK.parent/"msieve_general/driver"}
LIBS={"flint":"direct","pari":"pari"}
lib.SEEDS.update(q=67489,r=67493,s=67499,t=67511)
lib.LIMIT=compare.LIMIT=LIMIT
compare.ARMS.update(PATHS)

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def cases():
    return {r["id"]:r for r in read_rows(HERE/"challenge_inputs.tsv.gz") if int(r["id"].split("-")[-1])<3}

def roster(rot,c):
    ids=sorted(c)
    random.Random(f"independent-services-a/{rot}").shuffle(ids)
    for i in ids:
        arms=list(ARMS)
        random.Random(f"independent-services-b/{rot//2}/{i}").shuffle(arms)
        for a in arms[::(-1 if rot%2 else 1)]:
            yield i,a

def design():
    paths=[Path(__file__),HERE/"external_protocol.md",HERE/"msieve_build.json",HERE/"build_router.json",
           HERE/"challenge_inputs.tsv.gz",Path(compare.__file__),Path(lib.__file__),compare.A4,
           *PATHS.values(),*(lib.ARMS[a][0] for a in LIBS.values())]
    return dict(inputs=sorted(cases()),arms=ARMS,rotations=4,limit_ns=LIMIT,
                sha256={str(p):digest(p) for p in paths})

def native(c,arm,rot,slot):
    with tempfile.TemporaryDirectory(prefix="factor-general-") as scratch:
        old=os.environ.copy()
        try:
            os.environ.update(TMPDIR=scratch,SIQS_LEAF_THRESHOLD="513")
            if arm in PATHS:
                row=compare.request(c,arm,rot,slot)
                result=dict(status=row["status"],external_ns=row["external_ns"],cpu_ns=row["cpu_ns"],
                            peak_bytes=row["peak_bytes"],calls=row["a4_calls"],fallbacks=row["fallbacks"],
                            vector=row["vector"],error=row["error"])
            else:
                row=lib.measure(c,LIBS[arm],c["id"][0],rot,slot)
                result=dict(status=row["status"].replace("failed","failure"),external_ns=row["external_ns"],
                            cpu_ns=row["cpu_ns"],peak_bytes=row["peak_rss"],calls=row["calls"],
                            fallbacks="NA",vector=c["factors"] if row["status"]=="ok" else "NA",error=row["error"] or "-")
                if row["status"]=="ok":
                    assert row["digest"]==sha256(c["factors"].encode()).hexdigest()
        finally:
            os.environ.clear()
            os.environ.update(old)
    return dict(id=c["id"],arm=arm,rot=rot,slot=slot,**result)

def smoke():
    source=read_rows(STAGES/"confirmation_inputs.tsv.gz")
    easy=[dict(id="o-test",n_hex=f"{p:x}",bits=p.bit_length(),factors=v,max_exponent=e)
          for p,v,e in [(3,"3^1",1),(16,"2^4",4),(4375,"5^4,7^1",1)]]
    for c in easy+source[:3]:
        r=native(c,"msieve",0,0)
        assert r["status"]=="ok" and int(r["fallbacks"])==0,(r,c)
    print("6 complete Msieve vectors checked on prior inputs and multiplicities")

def run():
    group=cases()
    assert len(group)==48
    for rot in range(4):
        rows=[native(group[i],a,rot,slot) for slot,(i,a) in enumerate(roster(rot,group))]
        save_rows(HERE/f"library_{rot}.tsv.gz",rows)
        print(rot,Counter(r["status"] for r in rows),flush=True)

def analyse():
    c=cases()
    obs=defaultdict(list)
    for rot in range(4):
        data=read_rows(HERE/f"library_{rot}.tsv.gz")
        for slot,(r,(i,a)) in enumerate(zip(data,roster(rot,c),strict=True)):
            assert (r["id"],r["arm"],int(r["slot"]),int(r["rot"]))==(i,a,slot,rot)
            if r["status"]=="ok":
                assert r["vector"]==c[i]["factors"] and int(r["calls"])==len(r["vector"].split(","))
            else:
                assert r["status"] in ("timeout","failure")
            obs[i,a].append(r)
    summary=[]
    ratios=[]
    for panel in ("qr","st"):
        ids=[i for i in sorted(c) if i[0] in panel]
        values={}
        rss={}
        for arm in ARMS:
            rows=[r for i in ids for r in obs[i,arm]]
            stats=Counter(r["status"] for r in rows)
            endpoints={i:median(int(r["external_ns"]) if r["status"]=="ok" else LIMIT
                                for r in obs[i,arm]) for i in ids}
            if stats["ok"]==len(rows):
                values[arm]=endpoints
                rss[arm]=max(int(r["peak_bytes"]) for r in rows)
            summary.append(dict(panel=panel,arm=arm,n=len(ids),ok=stats["ok"],timeouts=stats["timeout"],
                                failures=stats["failure"],a4=sum(int(r["calls"]) for r in rows if r["status"]=="ok"),
                                fallbacks=sum(int(r["fallbacks"]) for r in rows if r["status"]=="ok" and r["fallbacks"]!="NA") if arm in PATHS else "NA",
                                mean_capped_ms=round(mean(endpoints.values())/1e6,5) if not stats["failure"] else "NA",
                                peak_MiB=round(rss[arm]/2**20,3) if arm in rss else "NA"))
        strata=defaultdict(list)
        for i in ids:
            strata[i.rsplit("-",1)[0]].append(i)
        for ref in ("msieve","flint","pari"):
            entry=dict(panel=panel,reference=ref,candidate="crossover",ratio="NA",lo95="NA",hi95="NA")
            if "crossover" in values and ref in values:
                def ratio(sample):
                    return sum(values[ref][i] for i in sample)/sum(values["crossover"][i] for i in sample)
                rng=random.Random("independent-fronts/"+panel)
                draws=sorted(ratio([i for group in strata.values() for i in rng.choices(group,k=len(group))]) for _ in range(10000))
                entry.update(ratio=round(ratio(ids),5),lo95=round(draws[249],5),hi95=round(draws[9749],5))
            ratios.append(entry)
    save_rows(HERE/"library_summary.tsv",summary)
    save_rows(HERE/"library_ratios.tsv",ratios)
    for r in summary: print(r)

if __name__=="__main__":
    action=sys.argv[1]
    if action=="smoke":
        smoke()
    elif action=="freeze":
        freeze(HERE/"library_pins.json",design())
    else:
        assert json.loads((HERE/"library_pins.json").read_text())==json.loads(json.dumps(design()))
        if action=="run":run()
        elif action=="analyse":analyse()
        else:raise ValueError(action)
