"""Verify holdout requests and summarize uncapped bounds and fully observed paired ratios."""
from collections import Counter,defaultdict
from itertools import combinations
import json
from math import inf,prod
from statistics import median,mean
from cover_holdout_bench import HERE,PINS,ARMS,ROTS,LIMIT,cases,design,order,path,read_rows,digest
from fresh_ordinary import save_rows
from compare_results import interval_sets

def cost_bounds(records):
    if any(r["status"]=="failure" for r in records):return None,None
    return tuple(median(int(r["external_ns"]) if r["status"]=="ok" else cap for r in records)
                 for cap in (LIMIT,inf))

def main():
    assert json.loads(PINS.read_text())==design()
    group=cases(); rr=defaultdict(list);statuses=Counter();a4=fallback=0
    for rot in ROTS:
        for slot,(r,(i,a)) in enumerate(zip(read_rows(path(rot)),order(group,rot),strict=True)):
            assert (r["id"],r["arm"],int(r["slot"]),int(r["rot"]))==(i,a,slot,rot)
            st=r["status"]
            assert st in ("ok","timeout","failure")
            statuses[st]+=1
            if st=="ok":
                c=group[i]
                v=[(int(p,16),int(e)) for p,e in (v.split("^") for v in r["vector"].split(","))]
                assert r["vector"]==c["factors"] and prod(p**e for p,e in v)==int(c["n_hex"],16)
                assert int(r["a4_calls"])==len(v)
                a4+=int(r["a4_calls"]);fallback+=int(r["fallbacks"])
            elif st=="timeout":assert int(r["external_ns"])==LIMIT
            rr[i,a].append(r)
    cells=[]
    for (i,a),records in sorted(rr.items()):
        states=Counter(r["status"] for r in records)
        assert len(records)==4
        lo,hi=cost_bounds(records)
        complete=states["ok"]==4
        def time(f):
            return median(int(r[f]) for r in records) if complete else "NA"
        q=dict(id=i,arm=a,ok=states["ok"],timeouts=states["timeout"],failures=states["failure"],
               lower_ns=lo if lo is not None else "NA",upper_ns=hi if hi is not None else "NA",
               capped_ns=lo if lo is not None else "NA",native_ns=time("native_ns"),cpu_ns=time("cpu_ns"),
               a4_ns=time("a4_ns"),setup_ns=time("setup_ns"),
               with_launch_ns=median(int(r["external_ns"])+int(r["launch_warm_ns"]) for r in records) if complete else "NA",
               peak_bytes=max(int(r["peak_bytes"]) for r in records if r["status"]=="ok") if states["ok"] else "NA")
        cells.append(q)
    save_rows(HERE/"cover_holdout_medians.tsv",cells)
    by={(r["id"],r["arm"]):r for r in cells};summary=[];ratios=[]
    for tag in ("y","z","yz"):
        ids=[i for i in sorted(group) if i[0] in tag]; complete={}
        for a in ARMS:
            obs=[by[i,a] for i in ids];s=Counter()
            for v in obs:s.update({k:v[k] for k in ("ok","timeouts","failures")})
            valid=s["ok"]==4*len(ids)
            q=dict(panel=tag,arm=a,inputs=len(ids),**s,
                   low_ms=mean(r["lower_ns"] for r in obs)/1e6 if not s["failures"] else "NA",
                   high_ms=mean(r["upper_ns"] for r in obs)/1e6 if not s["failures"] else "NA",
                   capped_ms=mean(r["capped_ns"] for r in obs)/1e6 if not s["failures"] else "NA",
                   cpu_ms=mean(r["cpu_ns"] for r in obs)/1e6 if valid else "NA",
                   with_launch_ms=mean(r["with_launch_ns"] for r in obs)/1e6 if valid else "NA",
                   peak_MiB=max(r["peak_bytes"] for r in obs)/2**20 if valid else "NA")
            if valid:complete[a]={i:by[i,a]["lower_ns"] for i in ids}
            summary.append(q)
        boot={a:[] for a in complete}
        for ii in interval_sets(ids):
            for a,v in complete.items():boot[a].append(sum(v[i] for i in ii))
        for ref,cand in combinations(ARMS,2):
            row=dict(panel=tag,reference=ref,candidate=cand,ratio="NA",lo95="NA",hi95="NA",wins="NA")
            if ref in complete and cand in complete:
                vals=sorted(x/y for x,y in zip(boot[ref],boot[cand],strict=True))
                x,y=complete[ref],complete[cand]
                row.update(ratio=sum(x.values())/sum(y.values()),lo95=vals[124],hi95=vals[4874],
                           wins=sum(x[i]>y[i] for i in ids))
            ratios.append(row)
    save_rows(HERE/"cover_holdout_summary.tsv",summary);save_rows(HERE/"cover_holdout_ratios.tsv",ratios)
    receipt=dict(requests=sum(statuses.values()),inputs=len(group),status=statuses,A4=a4,PARI_fallbacks=fallback,
                 sha256={p.name:digest(p) for p in (PINS,*(path(r) for r in ROTS),HERE/"cover_holdout_medians.tsv",
                         HERE/"cover_holdout_summary.tsv",HERE/"cover_holdout_ratios.tsv")})
    (HERE/"cover_holdout_audit.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(receipt)
if __name__=="__main__":main()
