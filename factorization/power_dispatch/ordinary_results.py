"""Audit paired ordinary integer requests and summarize timings and uncertainty."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
import random
from statistics import mean, median

from ordinary import HERE, ARMS, SEEDS, WIDTHS, ROTATIONS, draws, read_rows, save_rows
from study import freeze

PHASES = ("stage", "search", "factor", "a4", "other")


def audit(panel):
    labels = {r["id"]:r for r in read_rows(HERE/f"{panel}_inputs.tsv.gz")}
    draw = draws()[panel]
    assert len(labels) == len(draw) == 36
    factors = {}
    for c in draw:
        r = labels[c["id"]]
        assert all(r[k] == str(v) for k,v in c.items())
        parts = [(int(p,16),int(e)) for p,e in (z.split("^") for z in r["factors"].split(","))]
        assert parts == sorted(parts) and len(parts) == len({p for p,e in parts})
        assert all(p>=2 and e>=1 for p,e in parts)
        assert math.prod(p**e for p,e in parts) == int(r["n_hex"],16)
        assert math.gcd(*(e for p,e in parts)) == int(r["max_exponent"])
        factors[c["id"]] = parts
    blocks = read_rows(HERE/f"{panel}_blocks.tsv")
    expected = {(m,rot) for m in ARMS for rot in range(ROTATIONS)}
    assert len(blocks) == len(expected) == len({(b["method"],int(b["rotation"])) for b in blocks})
    assert {(b["method"],int(b["rotation"])) for b in blocks} == expected
    assert all(b["cap"] == "1" and int(b["brent_seed"]) == SEEDS[panel]+5689*int(b["rotation"]) for b in blocks)
    recorded = defaultdict(dict)
    counts = Counter()
    for r in read_rows(HERE/f"{panel}_calls.tsv.gz"):
        ident, method, rot = r["id"], r["method"], int(r["rotation"])
        c = labels[ident]
        assert rot not in recorded[ident,method] and (method,rot) in expected
        n = int(c["n_hex"],16); d = int(r["divisor_hex"],16)
        assert r["role"] == c["role"] and r["cap"] == "1"
        assert r["output_sha256"] == sha256(c["factors"].encode()).hexdigest()
        assert int(r["calls"]) == len(factors[ident])
        e = int(c["max_exponent"])
        attempted = method != "pari" and n.bit_length()>=192 and e == 1
        assert int(r["attempt"]) == int(attempted) and int(r["exponent"]) == (1 if method=="pari" else e)
        assert (not d or attempted and 1<d<n and n%d==0) and bool(d) == bool(int(r["pieces"]))
        if attempted:
            one = math.prod(p for p,v in factors[ident] if p<=65535 and v==1)
            small = math.prod(p for p,v in factors[ident] if p<=65535)
            if 1<one<n and method in ("residual","stock_residual"): assert d==one
            if 1<small<n and method=="raw_wide": assert d==small
        phases = {m:int(r[m+"_ns"]) for m in PHASES[:-1]}
        wall = int(r["wall_ns"])
        phases["other"] = wall-sum(phases.values())
        assert wall>0 and min(phases.values()) >= 0
        recorded[ident,method][rot] = dict(**phases,wall=wall,d=d,cpu=int(r["cpu_ns"]))
        counts[c["role"]+"_calls"]+=1
        counts[c["role"]+"_A4"]+=len(factors[ident])
    assert len(recorded)==len(labels)*len(ARMS) and all(set(rs)==set(range(3)) for rs in recorded.values())
    values={}
    for key, rs in recorded.items():
        middle=sorted(rs,key=lambda i:(rs[i]["wall"],i))[1]
        values[key]=rs[middle]
    counts["formal_primes"] = sum(c["role"]=="formal" and len(factors[i])==1 and factors[i][0][1]==1
                                  for i,c in labels.items())
    counts["formal_even"] = sum(c["role"]=="formal" and int(c["n_hex"],16)%2==0 for c in labels.values())
    return labels, values, blocks, counts


def percentiles(values):
    ordered=sorted(values)
    return (round(ordered[249],6),round(ordered[9749],6))


def summarize(panel):
    labels, values, blocks, counts=audit(panel)
    summaries,ratio_rows=[],[]
    for group in ("all",*WIDTHS):
        ids=[i for i,c in labels.items() if c["role"]=="formal" and
             (group=="all" or int(c["bits"])==group)]
        widths=WIDTHS if group=="all" else [group]
        strata=[[j for j,i in enumerate(ids) if int(labels[i]["bits"])==w] for w in widths]
        assert all(len(cell)==8 for cell in strata)
        times={}
        for method in ARMS:
            xs=[values[i,method] for i in ids]
            times[method]=[x["wall"] for x in xs]
            total=sum(times[method])
            bb=[b for b in blocks if b["method"]==method]
            row=dict(panel=panel,width=group,method=method,n=len(ids),
                mean_ms=round(mean(times[method])/1e6,6),median_ms=round(median(times[method])/1e6,6),
                largest_fraction=round(max(times[method])/total,6),
                startup_ms=round(median(int(b["setup_ns"]) for b in bb)/1e6,6),
                peak_MiB=round(max(int(b["peak_rss"]) for b in bb)/2**20,5),
                cpu_ms=round(mean(x["cpu"] for x in xs)/1e6,6))
            for field in PHASES:
                row[field+"_ms"]=round(mean(x[field] for x in xs)/1e6,6)
                row[field+"_share"]=round(sum(x[field] for x in xs)/total,6)
            summaries.append(row)
        rng=random.Random(f"ordinary-stratified-v1/{panel}/{group}")
        samples=[[rng.choice(cell) for cell in strata for _ in cell] for _ in range(10000)]
        cand=times["residual"]
        draws_c=[[cand[j] for j in sample] for sample in samples]
        sums_c=[sum(draw) for draw in draws_c]
        med_c=[median(draw) for draw in draws_c]
        for method,ref in times.items():
            if method=="residual": continue
            bs_mean=[]; bs_median=[]
            for sample,den,md in zip(samples,sums_c,med_c,strict=True):
                draw=[ref[j] for j in sample]
                bs_mean.append(sum(draw)/den); bs_median.append(median(draw)/md)
            lo,hi=percentiles(bs_mean); mlo,mhi=percentiles(bs_median)
            tr,tc=sum(ref),sum(cand)
            leave=[(tr-a)/(tc-b) for a,b in zip(ref,cand,strict=True)]
            wins=sum(a>b for a,b in zip(ref,cand,strict=True))
            ties=sum(a==b for a,b in zip(ref,cand,strict=True))
            ratio_rows.append(dict(panel=panel,width=group,reference=method,candidate="residual",n=len(ids),
                mean_ratio=round(tr/tc,6),mean_low95=lo,mean_high95=hi,
                median_ratio=round(median(ref)/median(cand),6),median_low95=mlo,median_high95=mhi,
                wins=wins,ties=ties,losses=len(ids)-wins-ties,
                exclude_one_low=round(min(leave),6),exclude_one_high=round(max(leave),6)))
    save_rows(HERE/f"ordinary_{panel}_summary.tsv",summaries)
    save_rows(HERE/f"ordinary_{panel}_ratios.tsv",ratio_rows)
    freeze(HERE/f"ordinary_{panel}_audit.json",dict(checks=counts))
    print(panel,dict(counts),flush=True)


if __name__=="__main__":
    for panel in SEEDS:
        summarize(panel)
