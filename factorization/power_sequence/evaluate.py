"""Check full results, substitutions of certified divisors and paired cost ratios."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
import math
from statistics import mean,median
from panels import HERE, PREVIOUS, Pari, PARI_LIB, read_rows, save_rows
from summary import draw_cell_indices, interval_row, MIXTURE
from refined_run import ARMS as REFINED_ARMS

CLOCKS=("wall","cpu","stage","search","factor","a4")


def inspect_certificate(n,parts,d,c):
    if d<=1 or c<=1 or c==d or c >= (1<<28) or n%c:
        raise ValueError("invalid substitution")
    m=0
    r=n
    while r%d==0:
        r//=d
        m+=1
    assert m>=2 and r%c==0
    # Use independently proved prime labels to verify r/c is an exact m-th power.
    ratio=r//c
    for p,e in parts:
        v=0
        while ratio%p==0:
            ratio//=p
            v+=1
        assert v%m==0
    assert ratio==1
    removed=n
    while removed%c==0:
        removed//=c
    vals=[]
    for p,e in parts:
        v=0
        while removed%p==0:
            removed//=p
            v+=1
        vals.append(v)
    assert removed==1
    return math.gcd(*vals)>1


def analyze(name,arms,candidate,pairs,expected_families):
    inputs=read_rows(HERE/f"{name}_inputs.tsv.gz")
    labels={r["id"]:r for r in inputs}
    parts={}
    primes=set()
    assert len(labels)==len(inputs)==len(expected_families)*12
    for r in inputs:
        pairs_pe=[(int(p,16),int(e)) for p,e in (z.split("^") for z in r["factors"].split(","))]
        assert all(p>=2 and e>=1 for p,e in pairs_pe) and pairs_pe==sorted(pairs_pe)
        assert len({p for p,e in pairs_pe})==len(pairs_pe)
        assert math.prod(p**e for p,e in pairs_pe)==int(r["n_hex"],16)
        assert math.gcd(*(e for _,e in pairs_pe))==int(r["max_exponent"])
        parts[r["id"]]=pairs_pe
        primes.update(p for p,e in pairs_pe)
    oracle=Pari(PARI_LIB)
    try:
        assert all(oracle.lib.isprime(oracle.lib.strtoi(str(p).encode())) for p in primes)
    finally:
        oracle.lib.pari_close()
    rows=read_rows(HERE/f"{name}_calls.tsv.gz")
    blocks=read_rows(HERE/f"{name}_blocks.tsv")
    caps=sorted({int(b["cap"]) for b in blocks})
    rots=sorted({int(b["rotation"]) for b in blocks})
    assert rots==[0,1,2]
    keys={(int(b["cap"]),b["method"],int(b["rotation"])) for b in blocks}
    assert len(keys)==len(blocks) and keys=={(c,m,r) for c in caps for m in arms for r in rots}
    obs=defaultdict(dict)
    counts=Counter()
    residual_cache={}
    for x in rows:
        c=labels[x["id"]]; k=(x["id"],int(x["cap"]),x["method"]); rot=int(x["rotation"])
        assert rot not in obs[k] and (k[1],k[2],rot) in keys and x["role"]==c["role"]
        assert hashlib.sha256(c["factors"].encode()).hexdigest()==x["output_sha256"]
        assert int(x["calls"])==len(parts[x["id"]])
        assert int(x["exponent"])==(1 if x["method"]=="pari" else int(c["max_exponent"]))
        n=int(c["n_hex"],16);d=int(x["divisor_hex"],16)
        eligible=k[2]!="pari" and int(c["bits"])>=192 and int(c["max_exponent"])==1
        assert int(x["attempt"])==int(eligible) and (not d or eligible and 1<d<n and n%d==0)
        assert bool(d)==bool(int(x["pieces"]))
        clocks={m:int(x[m+"_ns"]) for m in CLOCKS}
        assert min(clocks.values())>=0 and clocks["wall"]>=sum(clocks[m] for m in ("stage","search","factor","a4"))
        key=(x["id"],d)
        if key not in residual_cache:
            residual_cache[key]=False
            if d:
                rest=d
                vals=[]
                for p,e in parts[x["id"]]:
                    v=0
                    while rest%p==0:
                        rest//=p
                        v+=1
                    vals.append((e,v))
                assert rest==1
                copies=min(e//v for e,v in vals if v)
                residual_cache[key]=math.gcd(*(e-copies*v for e,v in vals))>1
        obs[k][rot]=dict(**clocks,d=d,attempt=eligible,changed=0,retained_power=0,
            multiplier_hit=bool(d and int(c["s"])==d),power_after_strip=residual_cache[key])
        counts[c["role"]+"_requests"]+=1
        counts[c["role"]+"_A4"]+=int(x["calls"])
    assert len(obs)==len(inputs)*len(arms)*len(caps)
    assert all(set(g)==set(rots) for g in obs.values())
    for ident,c in labels.items():
        for cap in caps:
            for alt,original in pairs.items():
                for rot in rots:
                    before=obs[ident,cap,original][rot]["d"]
                    after=obs[ident,cap,alt][rot]
                    if after["d"]!=before:
                        after["retained_power"]=int(inspect_certificate(int(c["n_hex"],16),parts[ident],before,after["d"]))
                        after["changed"]=1
    med={k:{m:median(x[m] for x in a.values()) for m in CLOCKS} for k,a in obs.items()}
    summaries=[]; ratios=[]
    for fam in (*expected_families,MIXTURE):
        cases=[c for c in inputs if c["role"]=="formal" and (fam==MIXTURE or c["family"]==fam)]
        bins=defaultdict(list)
        for c in cases: bins[c["family"],c["cell"]].append(c["id"])
        assert all(len(ids)==2 for ids in bins.values())
        draws=draw_cell_indices(name,fam,bins)
        totals={}
        for cap in caps:
            for method in arms:
                sums=[]
                for ids in bins.values():
                    a,b=(med[i,cap,method]["wall"] for i in ids)
                    sums.append((2*a,a+b,a+b,2*b))
                totals[cap,method]=[sum(table[i] for table,i in zip(sums,pick,strict=True)) for pick in draws]
                bs=[b for b in blocks if int(b["cap"])==cap and b["method"]==method]
                g=[row for case in cases for row in obs[case["id"],cap,method].values()]
                s=dict(family=fam,cap=cap,method=method,inputs=len(cases),requests=len(g),
                       hits=sum(bool(row["d"]) for row in g),changed=sum(row["changed"] for row in g),
                       multiplier_hits=sum(row["multiplier_hit"] for row in g),
                       power_after_strip=sum(row["power_after_strip"] for row in g),
                       retained_power=sum(row["retained_power"] for row in g),
                       peak_MiB=round(max(int(b["peak_rss"]) for b in bs)/2**20,5),
                       setup_ms=round(median(int(b["setup_ns"]) for b in bs)/1e6,5))
                for m in CLOCKS:
                    s[m+"_us"]=round(mean(med[c["id"],cap,method][m] for c in cases)/1000,5)
                summaries.append(s)
        for cap in caps:
            for method in arms:
                if method!=candidate:
                    ratios.append(interval_row(fam,cases,med,totals,(cap,method),(cap,candidate)))
        if len(caps)==2:
            ratios.append(interval_row(fam,cases,med,totals,(1,candidate),(2,candidate)))
    save_rows(HERE/f"{name}_summary.tsv",summaries)
    save_rows(HERE/f"{name}_ratios.tsv",ratios)
    receipt=dict(checked_counts=counts,distinct_labels=len(primes),distinct_inputs=len(inputs))
    (HERE/f"{name}_audit.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(name,dict(counts),flush=True)


if __name__=="__main__":
    from refinement_panels import FAMILIES as REFINEMENT
    import sys
    for name in sys.argv[1:]:
        if name in ("c","d"):
            pairs={"refined":"hybrid","stock_refined":"hybrid","brent_refined":"brent","brent_stock":"brent"}
            analyze(name,REFINED_ARMS,"refined",pairs,REFINEMENT)
        else:
            from broad_panels import FAMILIES as BROAD
            from broad_run import ARMS as BROAD_ARMS
            analyze(name,BROAD_ARMS,"broad_full_brent",{},BROAD)
