"""Compare the two combinations with external libraries on fresh O/P integers."""
import argparse
from collections import Counter, defaultdict
import json
import random
from statistics import mean,median
from pathlib import Path
import compare
from compare import HERE, STOCK, LIMIT, sha, read_rows, save_rows, freeze
from compare_results import bounds, interval_sets
import ordinary_flint as native

PATHS=dict(compare.ARMS)
PATHS={k:PATHS[k] for k in ("stock","retained","paired")}
PATHS.update(combined=STOCK.parent/"combined/all/driver", crossover=STOCK.parent/"combined/above/driver",
             msiqs_leaf=STOCK.parent/"external_leaf/driver")
EXTERNAL={"flint":"direct","pari":"pari"}
ARMS=(*PATHS,*EXTERNAL)
ROTS=range(4)
PINS=HERE/"confirmation_pins.json"


def raw_cases():
    c=read_rows(HERE/"confirmation_inputs.tsv.gz")
    result={r["id"]:r for r in c}
    assert len(c)==len(result)==64
    return result


def roster(rot,inputs):
    ids=sorted(inputs)
    random.Random(f"siqs-OP-inputs/{rot}").shuffle(ids)
    for i in ids:
        arms=list(ARMS)
        random.Random(f"siqs-OP-arms/{rot//2}/{i}").shuffle(arms)
        if rot%2:arms.reverse()
        for arm in arms: yield i,arm


def pins():
    return dict(arms=list(ARMS),limit=LIMIT,rotations=list(ROTS),sha256={
        str(p):sha(p) for p in (HERE/"confirmation.py", HERE/"confirmation_protocol.md",
          HERE/"confirmation_population.json", HERE/"confirmation_inputs.tsv.gz",HERE/"comparison_pins.json",
          HERE/"external_leaf_build.json", HERE/"combined_build.json",
          STOCK.parent/"external_leaf/libexternal_gmp_siqs.dylib", compare.A4,
          Path(native.__file__),*(native.ARMS[m][0] for m in EXTERNAL.values()),*PATHS.values())})


def run():
    cases=raw_cases()
    compare.ARMS.update(PATHS)
    native.LIMIT=LIMIT
    native.SEEDS.update(o=89759,p=89767)
    for rot in ROTS:
        records=[]
        for order,(i,arm) in enumerate(roster(rot,cases)):
            c=cases[i]
            if arm in PATHS:
                r=compare.request(c,arm,rot,order)
                row={k:r[k] for k in ("id","arm","slot","rot","status","external_ns","cpu_ns",
                                       "setup_ns","peak_bytes","a4_calls","error")}
                row["digest"] = native.sha(r["vector"].encode()) if r["status"]=="ok" else "NA"
            else:
                r=native.measure(c,EXTERNAL[arm],i[0],rot,order)
                row=dict(id=i,arm=arm,slot=order,rot=rot,status=r["status"],external_ns=r["external_ns"],
                         cpu_ns=r["cpu_ns"],setup_ns=r["setup_ns"],peak_bytes=r["peak_rss"],
                         a4_calls=r["calls"],error=r["error"] or "-",digest=r["digest"] or "NA")
                if row["status"]=="failed":row["status"]="failure"
            records.append(row)
        save_rows(HERE/f"confirmation_{rot}.tsv.gz",records)
        print(rot,Counter(r["status"] for r in records),flush=True)


def report():
    group=raw_cases(); g=defaultdict(list); counts=Counter()
    for rot in ROTS:
        data=read_rows(HERE/f"confirmation_{rot}.tsv.gz")
        for j,(r,(i,arm)) in enumerate(zip(data,roster(rot,group),strict=True)):
            assert (int(r["rot"]),int(r["slot"]),r["id"],r["arm"])==(rot,j,i,arm)
            state=r["status"]; assert state in ("ok","timeout","failure")
            counts[state]+=1
            if state=="ok":
                assert r["digest"]==native.sha(group[i]["factors"].encode())
                assert int(r["a4_calls"])==len(group[i]["factors"].split(","))
                counts["A4"]+=int(r["a4_calls"])
            elif state=="timeout":assert int(r["external_ns"])==LIMIT
            g[i,arm].append(r)
    for rows in g.values():assert sum(int(r["slot"])%len(ARMS) for r in rows)==2*(len(ARMS)-1)
    sums=[]; ratios=[]
    for subset in ("o","p","op"):
        ids=sorted(i for i in group if i[0] in subset)
        values={}
        for arm in ARMS:
            each={i:bounds(g[i,arm]) for i in ids}
            obs=[r for i in ids for r in g[i,arm]]
            stats=Counter(r["status"] for r in obs)
            row=dict(panels=subset,arm=arm,n=len(ids),ok=stats["ok"],timeouts=stats["timeout"],
                     failures=stats["failure"],mean_lo_ms="NA",mean_hi_ms="NA",cpu_ms="NA",peak_MiB="NA")
            if not stats["failure"]:
                row["mean_lo_ms"],row["mean_hi_ms"]=(round(mean(v[j] for v in each.values())/1e6,6) for j in (0,1))
            if stats["ok"]==len(obs):
                values[arm]={i:v[0] for i,v in each.items()}
                row["cpu_ms"]=round(mean(median(int(r["cpu_ns"]) for r in g[i,arm]) for i in ids)/1e6,6)
                row["peak_MiB"]=round(max(int(r["peak_bytes"]) for r in obs)/2**20,4)
            sums.append(row)
        pairs=[("paired","crossover"),("paired","combined"),("combined","crossover"),
               *((reference,candidate) for reference in ("stock","retained","msiqs_leaf","flint","pari")
                 for candidate in ("paired","combined","crossover"))]
        for ref,cand in pairs:
            row=dict(panels=subset,reference=ref,candidate=cand,ratio="NA",lo95="NA",hi95="NA",wins="NA")
            if ref in values and cand in values:
                a,b=values[ref],values[cand]
                def ratio(xs):return sum(a[i] for i in xs)/sum(b[i] for i in xs)
                sims=sorted(ratio(x) for x in interval_sets(ids))
                row.update(ratio=round(ratio(ids),6),lo95=round(sims[124],6),hi95=round(sims[4874],6),
                           wins=sum(a[i]>b[i] for i in ids))
            ratios.append(row)
    save_rows(HERE/"confirmation_summary.tsv",sums)
    save_rows(HERE/"confirmation_ratios.tsv",ratios)
    (HERE/"confirmation_audit.json").write_text(json.dumps(counts,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","run","report"))
    action=p.parse_args().action
    if action=="freeze":freeze(PINS,pins())
    else:
        assert pins()==json.loads(PINS.read_text())
        (run if action=="run" else report)()
