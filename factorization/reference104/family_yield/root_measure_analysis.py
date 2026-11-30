"""Summarize every prospectively planned family-policy cell and paired ratios with complete coverage."""
from collections import Counter,defaultdict
from pathlib import Path
import random
from statistics import mean,median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from wider_sign.study import read,save
from family_yield.root_measure import ARMS,CONTRASTS
from family_yield.root_panel import SEEDS,WIDTHS

METRICS=("wall_ns","cpu_ns","factor_ns","a4_ns")


def ratio(draws,x,y):
    r=sorted(sum(x[i] for i in g)/sum(y[i] for i in g) for g in draws)
    return dict(ratio=round(sum(x)/sum(y),6),lo=round(r[124],6),hi=round(r[4874],6))


def main():
    cases={r["n_hex"]:r for r in read(HERE/"root_panel_inputs.tsv") if r["group"]=="balanced"}
    blocks=read(HERE/"root_measure_blocks.tsv")
    calls=read(HERE/"root_measure_calls.tsv.gz")
    warm=read(HERE/"root_measure_warm.tsv.gz")
    fail=read(HERE/"root_measure_failures.tsv")
    observations=defaultdict(dict)
    good=set()
    import json
    active=json.loads((HERE/'root_measure_pins.json').read_text())['arms']
    assert len(cases)==18 and len(blocks)==18*len(active)
    for b in blocks:
        g=int(b["repeat"]),int(b["bits"]),int(b["workers"]),b["arm"]
        assert b["requested"]=="7"
        if b["status"]=="0":
            assert b["returned"]==b["valid"]=="7" and int(b["peak_rss_bytes"])>0 and int(b["block_ns"])>0
            good.add(g)
    for r in calls:
        n=r["n_hex"]; case=cases[n]; cap=int(r["workers"]); arm=r["arm"]; rep=int(r["repeat"])
        assert all(case[k]==r[k] for k in ("p_hex","q_hex","seed","index","bits","group"))
        assert int(r["p_hex"],16)*int(r["q_hex"],16)==int(n,16) and {r["p_status"],r["q_status"]}<={"1","2"}
        assert 0<int(r["factor_ns"]) and 0<int(r["a4_ns"]) and int(r["factor_ns"])+int(r["a4_ns"])<=int(r["wall_ns"])
        assert rep not in observations[n,cap,arm]
        observations[n,cap,arm][rep]=r
    coverage=[]; summary=[]; ratios=[]; scaling=[]
    for bits in (0,*WIDTHS):
        ns=sorted(n for n,r in cases.items() if bits in (0,int(r["bits"])))
        widths=WIDTHS if bits==0 else (bits,)
        strata=[[i for i,n in enumerate(ns) if int(cases[n]["seed"])==s and int(cases[n]["bits"])==w]
                for s in SEEDS for w in widths]
        assert {len(g) for g in strata}=={3}
        rng=random.Random(f"root-setup-ratios/{bits}")
        draws=[[i for g in strata for i in rng.choices(g,k=3)] for _ in range(5000)]
        avg={}
        for cap in (1,2):
            for arm in active:
                receipts=[b for b in blocks if b["arm"]==arm and int(b["workers"])==cap and int(b["bits"]) in widths]
                declared=len(ns)*3
                actual=sum(len(observations[n,cap,arm]) for n in ns)
                goodblocks=sum((rep,w,cap,arm) in good for rep in range(3) for w in widths)
                complete=actual==declared and goodblocks==len(receipts)
                key=dict(bits=bits or "all",workers=cap,arm=arm)
                coverage.append(dict(**key,planned_requests=declared,valid_requests=actual,
                                     complete_inputs=sum(set(observations[n,cap,arm])=={0,1,2} for n in ns),
                                     complete_blocks=goodblocks,planned_blocks=len(receipts)))
                if not complete: continue
                mids={m:[median(int(r[m]) for r in observations[n,cap,arm].values()) for n in ns] for m in METRICS}
                avg[cap,arm]=mids
                busy=[float(b["host_busy_pct"]) for b in receipts if b["host_busy_pct"]]
                summary.append(dict(**key,inputs=len(ns),**{m[:-3]+"_ms":round(mean(ms)/1e6,6) for m,ms in mids.items()},
                                    max_block_rss_MiB=round(max(int(b["peak_rss_bytes"]) for b in receipts)/2**20,4),
                                    mean_block_wall_ms=round(mean(int(b["block_ns"]) for b in receipts)/1e6,6),
                                    mean_host_busy_pct=round(mean(busy),3) if busy else "",host_readings=len(busy)))
            for prior,new in CONTRASTS:
                if (cap,prior) not in avg or (cap,new) not in avg: continue
                x,y=avg[cap,prior]["wall_ns"],avg[cap,new]["wall_ns"]
                ratios.append(dict(bits=bits or "all",workers=cap,reference=prior,candidate=new,
                                   inputs=len(ns),**ratio(draws,x,y),candidate_wins=sum(a>b for a,b in zip(x,y))))
        for name in active:
            if (1,name) in avg and (2,name) in avg:
                x,y=avg[1,name],avg[2,name]
                scaling.append(dict(bits=bits or "all",arm=name,inputs=len(ns),**ratio(draws,x["wall_ns"],y["wall_ns"]),
                                    cpu_two_over_one=round(sum(y["cpu_ns"])/sum(x["cpu_ns"]),6)))
    templates={
        "coverage":("bits workers arm planned_requests valid_requests complete_inputs complete_blocks planned_blocks",coverage),
        "summary":("bits workers arm inputs wall_ms cpu_ms factor_ms a4_ms max_block_rss_MiB mean_block_wall_ms mean_host_busy_pct host_readings",summary),
        "ratios":("bits workers reference candidate inputs ratio lo hi candidate_wins",ratios),
        "scaling":("bits arm inputs ratio lo hi cpu_two_over_one",scaling),
    }
    for name,(fields,result) in templates.items(): save(HERE/f"root_measure_{name}.tsv",fields.split(),result)
    statuses=Counter(r[s] for r in calls for s in ("p_status","q_status"))
    print(len(calls),"formal,",len(warm),"warm-ups,",len(fail),"failure rows; factor statuses",dict(statuses))


if __name__=="__main__":
    main()
