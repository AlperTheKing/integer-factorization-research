"""Audit complete timings, factor search hits and paired intervals by family."""
from collections import Counter, defaultdict
import hashlib
from itertools import product
import json
import math
import random
import statistics
import sys

from residue_panel import HERE, FAMILIES, SEEDS
from residue_bench import ROSTER, ROTATIONS, METHODS, SEARCH
from panel_paths import PARI_LIB
from trace_check_atoms import Pari
from study import read_rows, save_rows

CLOCKS = ("wall","cpu","search","stage","factor","a4")


def audit(cases):
    labels, primes = set(), set()
    for r in cases:
        assert r["id"] not in labels
        labels.add(r["id"])
        n = int(r["n_hex"],16)
        vec = [(int(p,16),int(e)) for p,e in (s.split("^") for s in r["factors"].split(","))]
        assert vec==sorted(vec) and len(set(p for p,e in vec))==len(vec)
        assert all(e>0 and p>1 for p,e in vec)
        assert math.prod(p**e for p,e in vec)==n and math.gcd(*(e for p,e in vec))==int(r["max_exponent"])
        primes.update(p for p,e in vec)
        if int(r["k"]):
            assert int(r["s"])*int(r["b"])**int(r["k"])==n
        assert n.bit_length()==int(r["bits"])
    oracle=Pari(PARI_LIB)
    try:
        assert all(oracle.lib.isprime(oracle.lib.strtoi(str(p).encode())) for p in sorted(primes))
    finally:
        oracle.lib.pari_close()
    return len(primes)


def draw_totals(name,family,inputs,med,cap,methods=METHODS):
    cells=defaultdict(list)
    for r in inputs:
        cells[r["cell"]].append(r["id"])
    assert sorted(map(len,cells.values()))==[4]*4
    rng=random.Random(f"hidden-resampling/{name}/{family}")
    keys=list(cells)
    draws=[tuple(rng.randrange(256) for _ in keys) for _ in range(5000)]
    choices=list(product(range(4),repeat=4))
    totals={}
    for m in methods:
        bycell=[]
        for key in keys:
            vals=[med[i,cap,m]["wall"] for i in cells[key]]
            bycell.append([sum(vals[j] for j in pick) for pick in choices])
        totals[m]=[sum(table[i] for table,i in zip(bycell,draw)) for draw in draws]
    return totals


def analyze(name):
    cases=read_rows(HERE/f"{name}_inputs.tsv.gz")
    prime_count=audit(cases)
    labels={c["id"]:c for c in cases}
    rows=read_rows(HERE/f"{name}_calls.tsv.gz")
    blocks=read_rows(HERE/f"{name}_blocks.tsv")
    assert len(cases)==140 and len(rows)==len(cases)*len(ROSTER)*ROTATIONS
    assert {(r["method"],int(r["cap"]),int(r["rotation"])) for r in blocks}=={
        (m,c,k) for c,m in ROSTER for k in range(ROTATIONS)} and len(blocks)==len(ROSTER)*ROTATIONS
    totals=Counter()
    series=defaultdict(list)
    for r in rows:
        c=labels[r["id"]]
        method=r["method"]
        assert r["role"]==c["role"] and hashlib.sha256(c["factors"].encode()).hexdigest()==r["output_sha256"]
        assert len(c["factors"].split(","))==int(r["calls"])
        assert int(r["exponent"])==(1 if method=="parifull" else int(c["max_exponent"]))
        eligible=int(c["bits"])>=192 and int(c["max_exponent"])==1
        assert int(r["attempt"])==int(method in SEARCH and eligible)
        d=int(r["divisor_hex"],16)
        assert (int(r["pieces"])>0)==bool(d)
        if d:
            n=int(c["n_hex"],16)
            assert 1<d<n and n%d==0 and int(r["attempt"])
        totals[c["role"]+"_a4"]+=int(r["calls"])
        totals[c["role"]+"_requests"]+=1
        k=r["id"],int(r["cap"]),method
        series[k].append(r)
    assert len(series)==len(cases)*len(ROSTER)
    med={}
    for key,obs in series.items():
        assert sorted(int(r["rotation"]) for r in obs)==list(range(ROTATIONS))
        assert len({r["divisor_hex"] for r in obs})==1
        med[key]={k:statistics.median(int(r[k+"_ns"]) for r in obs) for k in CLOCKS}
        med[key]["hit"]=int(obs[0]["divisor_hex"],16)>0
        med[key]["hit_label"]=med[key]["hit"] and int(obs[0]["divisor_hex"],16)==int(labels[key[0]]["s"])
        med[key]["power_residual"]=False
        if med[key]["hit"]:
            divisor=int(obs[0]["divisor_hex"],16)
            parts=[(int(p,16),int(e)) for p,e in
                   (s.split("^") for s in labels[key[0]]["factors"].split(","))]
            valuations=[]
            for prime,exponent in parts:
                count=0
                while divisor%prime==0:
                    divisor//=prime
                    count+=1
                valuations.append((exponent,count))
            assert divisor==1
            max_copies=min(exponent//count for exponent,count in valuations if count)
            remainder_powers=[exponent-count*max_copies for exponent,count in valuations]
            med[key]["power_residual"]=math.gcd(*remainder_powers)>1
    summary,ratios=[],[]
    for family in FAMILIES:
        inputs=[r for r in cases if r["family"]==family and r["role"]=="formal"]
        assert len(inputs)==16
        for cap in (1,2):
            bootstrap=draw_totals(name,family,inputs,med,cap)
            for method in METHODS:
                data=[med[r["id"],cap,method] for r in inputs]
                block=[r for r in blocks if r["method"]==method and int(r["cap"])==cap]
                s=dict(family=family,cap=cap,method=method,n=len(data),
                       hits=sum(x["hit"] for x in data),hidden_s_hits=sum(x["hit_label"] for x in data),
                       nontrivial_power_residuals=sum(x["power_residual"] for x in data))
                for k in CLOCKS:
                    s[k+"_us"]=round(statistics.mean(x[k] for x in data)/1000,5)
                s["setup_ms"]=round(statistics.median(int(r["setup_ns"]) for r in block)/1e6,5)
                s["peak_MiB"]=round(max(int(r["peak_rss"]) for r in block)/2**20,5)
                summary.append(s)
            for candidate in ("res1","res2","resimage"):
                for ref in ("hrust","parifull","trial","flinttrial"):
                    a,b=([med[c["id"],cap,m]["wall"] for c in inputs] for m in (ref,candidate))
                    paired=sorted(x/y for x,y in zip(bootstrap[ref],bootstrap[candidate]))
                    ratios.append(dict(family=family,cap=cap,candidate=candidate,reference=ref,
                        ratio=round(sum(a)/sum(b),6),low95=round(paired[124],6),
                        high95=round(paired[4874],6),wins=sum(x>y for x,y in zip(a,b))))
    save_rows(HERE/f"{name}_summary.tsv",summary)
    save_rows(HERE/f"{name}_ratios.tsv",ratios)
    (HERE/f"{name}_check.json").write_text(json.dumps(dict(totals=totals,distinct_primes=prime_count,
            inputs=len(cases),rotations=ROTATIONS),indent=2)+"\n")
    print(name,dict(totals),prime_count)


if __name__=="__main__":
    panels=("first","repeat","route1","route2",*SEEDS)
    archive=[r["n_hex"] for p in panels for r in read_rows(HERE/f"{p}_inputs.tsv.gz")]
    assert len(archive)==len(set(archive))==1020
    for name in sys.argv[1:]:
        analyze(name)
