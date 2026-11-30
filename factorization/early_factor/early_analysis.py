"""Independent paired whole-input audit, stratified intervals, and capped-latency results."""
from collections import Counter,defaultdict
from itertools import combinations
import json,math
from statistics import mean,median
from early_bench import HERE,ARMS,ROTS,LIMIT,PINS,path,digest,design,order,cases,read_rows,save_rows,interval_sets

def analyze():
    assert json.loads(PINS.read_text())==design()
    group=cases();raw=defaultdict(list);states=Counter();a4=0;fallbacks=0
    for rot in ROTS:
        for slot,(r,(i,a)) in enumerate(zip(read_rows(path(rot)),order(group,rot),strict=True)):
            assert (r["id"],r["arm"],int(r["slot"]),int(r["rot"]))==(i,a,slot,rot)
            status=r["status"];states[status]+=1
            if status=="ok":
                assert r["vector"]==group[i]["factors"]
                assert 0<int(r["native_ns"])<=int(r["external_ns"])
                assert int(r["a4_calls"])==len(r["vector"].split(","))
                a4+=int(r["a4_calls"]);fallbacks+=int(r["fallbacks"])
            elif status=="timeout": assert int(r["external_ns"])==LIMIT
            else:assert status=="failure" and r["error"]!="-"
            raw[i,a].append(r)
    cells={}
    for (i,a),rr in raw.items():
        slots=[int(r["slot"])%len(ARMS) for r in rr]
        assert len(rr)==4 and slots[0]+slots[1]==slots[2]+slots[3]==len(ARMS)-1
        s=Counter(r["status"] for r in rr); good=[r for r in rr if r["status"]=="ok"]
        row=dict(id=i,arm=a,ok=s["ok"],timeouts=s["timeout"],failures=s["failure"],
                 fallbacks=sum(int(r["fallbacks"]) for r in good))
        for metric in ("external","launch_charged","cpu","rss"):
            row[metric]="NA"
        row["capped"]="NA";row["unlimited_upper"]="NA"
        if not s["failure"]:
            vals=[int(r["external_ns"]) for r in rr]
            row["capped"]=median(min(v,LIMIT) for v in vals)
            row["unlimited_upper"]=median(v if r["status"]=="ok" else math.inf for v,r in zip(vals,rr))
        if len(good)==4:
            row.update(external=median(int(r["external_ns"]) for r in rr),
                       launch_charged=median(int(r["external_ns"])+int(r["launch_warm_ns"]) for r in rr),
                       cpu=median(int(r["cpu_ns"]) for r in rr),rss=max(int(r["peak_bytes"]) for r in rr))
        cells[i,a]=row
    assert len(cells)==len(ARMS)*len(group)
    save_rows(HERE/"service_medians.tsv",list(cells.values()))
    sums=[];ratios=[]
    for tag in ("u","v","uv","w","x","wx"):
        ids=sorted(i for i in group if i[0] in tag)
        ci_input={}
        for arm in ARMS:
            rows=[cells[i,arm] for i in ids]
            summary=dict(panels=tag,arm=arm,inputs=len(rows),ok=sum(r["ok"] for r in rows),
                         timeout=sum(r["timeouts"] for r in rows),failure=sum(r["failures"] for r in rows),
                         fallbacks=sum(r["fallbacks"] for r in rows),mean_ms="NA",capped_ms="NA",upper_ms="NA",
                         launch_charged_ms="NA",cpu_ms="NA",peak_MiB="NA")
            if not summary["failure"]:
                summary.update(capped_ms=mean(r["capped"] for r in rows)/1e6,upper_ms=mean(r["unlimited_upper"] for r in rows)/1e6)
            if summary["ok"]==4*len(rows):
                for key,target in (("external","mean_ms"),("launch_charged","launch_charged_ms"),("cpu","cpu_ms")):
                    summary[target]=mean(r[key] for r in rows)/1e6
                summary["peak_MiB"]=max(r["rss"] for r in rows)/2**20
                ci_input[arm]={i:cells[i,arm]["external"] for i in ids}
            sums.append(summary)
        draws={a:[] for a in ci_input}
        for ii in interval_sets(ids):
            for a,x in ci_input.items():draws[a].append(sum(x[i] for i in ii))
        for ref,cand in combinations(ARMS,2):
            entry=dict(panels=tag,reference=ref,candidate=cand,ratio="NA",lo95="NA",hi95="NA",wins="NA",drop_one_min="NA",drop_one_max="NA")
            if ref in draws and cand in draws:
                vals=sorted(x/y for x,y in zip(draws[ref],draws[cand]))
                x=sum(ci_input[ref].values());y=sum(ci_input[cand].values())
                leave=[(x-ci_input[ref][i])/(y-ci_input[cand][i]) for i in ids]
                entry.update(ratio=x/y,lo95=vals[124],hi95=vals[4874],
                             wins=sum(ci_input[ref][i]>ci_input[cand][i] for i in ids),
                             drop_one_min=min(leave),drop_one_max=max(leave))
            ratios.append(entry)
    save_rows(HERE/"service_summary.tsv",sums);save_rows(HERE/"service_ratios.tsv",ratios)
    (HERE/"service_audit.json").write_text(json.dumps(dict(cases=len(group),arms=len(ARMS),states=states,a4=a4,
        pari_fallbacks=fallbacks,hashes={p.name:digest(p) for p in (PINS,*(path(rot) for rot in ROTS),
            HERE/"service_medians.tsv",HERE/"service_summary.tsv",HERE/"service_ratios.tsv")}),indent=2)+"\n")
    print(states,a4,fallbacks)
if __name__=="__main__":analyze()
