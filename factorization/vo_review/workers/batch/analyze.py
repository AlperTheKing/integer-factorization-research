"""Check labelled outputs and calculate exact two-lane makespans for the archived batches."""
from bisect import bisect_left
import csv
import gzip
import json
import random
from statistics import median

from run import HERE, TRANSFER, configs


def sums(items):
    possible=[(0,0)]
    for i,w in enumerate(items):
        possible += [(s+w,m | 1<<i) for s,m in possible]
    return possible


def exact_partition(weights):
    half=len(weights)//2
    left=sums(weights[:half])
    right=sorted(sums(weights[half:]))
    vals=[s for s,_ in right]
    total=sum(weights)
    # For fixed left sum, only the two neighbours of half of the grand total can be optimal.
    best=(total,0)
    for a,ma in left:
        i=bisect_left(vals,(total+1)//2-a)
        for j in (i-1,i):
            if 0<=j<len(right):
                b,mb=right[j]
                mask=ma | mb<<half
                best=min(best,(max(a+b,total-a-b),mask))
    t,mask=best
    side=sum(v for i,v in enumerate(weights) if mask>>i&1)
    assert t==max(side,total-side)
    return t,mask


def makespan(weights,assignment):
    load=[0,0]
    for w,i in zip(weights,assignment):
        load[i]+=w
    return max(load)


def table(name,rows):
    with (HERE/name).open("w") as f:
        writer=csv.DictWriter(f,list(rows[0]),delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    with gzip.open(HERE/"receipts.jsonl.gz","rt") as f:
        raw=[json.loads(s) for s in f]
    with (TRANSFER/"inputs.tsv").open() as f:
        fixtures=list(csv.DictReader(f,delimiter="\t"))
    panel={r["n_hex"]:r for r in fixtures}
    cases=[r["n_hex"] for r in fixtures if r["group"]=="balanced"]
    warm=[r["n_hex"] for r in fixtures if r["group"]=="warm"]
    by={}
    blocks=[]
    for b in raw:
        rep=b["rotation"];conf=(b["arm"],b["mode"],b["cap"])
        key=(*conf,rep)
        assert key not in by and conf in configs()
        jobs=list(cases)
        random.Random(f"transfer-batch/jobs/{rep}").shuffle(jobs)
        w=[r for r in b["rows"] if r["group"]=="warm"]
        records=[r for r in b["rows"] if r["group"]=="balanced"]
        assert sorted(r["child"] for r in w)==list(range(b["processes"]))
        assert all(r["n"]==warm[2*rep] for r in w)
        assert len(records)==18 and {r["n"] for r in records}==set(cases)
        for r in b["rows"]:
            f=panel[r["n"]]
            assert all(r[k]==b[k] for k in ("arm","mode","rotation","processes","cap"))
            assert r["driver_mode"]==f"retained{b['cap']}"
            assert [r["p"],r["q"]]==[f["p_hex"],f["q_hex"]]
            assert int(r["n"],16)==int(r["p"],16)*int(r["q"],16)
            assert r["p_status"] in {"1","2"} and r["q_status"] in {"1","2"}
            assert r["wall_ns"] >= r["a4_ns"]+r["factor_ns"]>0
            if r["group"]=="balanced":
                assert r["n"]==jobs[r["dispatch"]]
                if b["mode"]=="static": assert r["child"]==r["dispatch"]%2
        assert all(c["exitcode"]==0 for c in b["child_usage"])
        assert sum(c["peak_rss_bytes"] for c in b["child_usage"])==b["rss_sum_bytes"]
        assert sum(r["cpu_ns"] for r in records)==b["service_cpu_ns"]
        by[key]=b
        blocks.append({k:b[k] for k in ("rotation","arm","mode","cap","processes","batch_ns","warm_setup_ns",
                                        "service_cpu_ns","rss_sum_bytes")})
    assert len(by)==30 and sum(len(b["rows"]) for b in raw)==588
    table("blocks.tsv",blocks)
    models=[]
    for arm in sorted({a for a,_,_ in configs()}):
        for rep in range(3):
            single=by[arm,"one",1,rep]
            jobs=sorted((r for r in single["rows"] if r["group"]=="balanced"),key=lambda r:r["dispatch"])
            weights=[r["wall_ns"] for r in jobs]
            opt,mask=exact_partition(weights)
            workers=[0,0]
            for w in weights:
                i=min(range(2),key=lambda j:workers[j])
                workers[i]+=w
            static=makespan(weights,[i%2 for i in range(len(weights))])
            assert 2*opt>=sum(weights) and opt<=min(max(workers),static)
            rec=dict(arm=arm,rotation=rep,serial_service_ns=sum(weights),
                     optimal_two_ns=opt,first_lane_mask=hex(mask),optimal_ratio=round(sum(weights)/opt,6),
                     static_model_ns=static,dynamic_model_ns=max(workers))
            for mode in ("static","dynamic"):
                b=by[arm,mode,1,rep]
                rs=sorted((r for r in b["rows"] if r["group"]=="balanced"),key=lambda r:r["dispatch"])
                assigned=[r["child"] for r in rs]
                rec[mode+"_actual_assignment_model_ns"]=makespan(weights,assigned)
                rec[mode+"_paid_ns"]=b["batch_ns"]
            models.append(rec)
    table("load.tsv",models)
    summary=[]
    for arm,mode,cap in configs():
        g=[by[arm,mode,cap,rep] for rep in range(3)]
        serial=[by[arm,"one",1,rep] for rep in range(3)]
        wall=[b["batch_ns"]/1e9 for b in g]
        speed=[s["batch_ns"]/b["batch_ns"] for s,b in zip(serial,g)]
        summary.append(dict(arm=arm,mode=mode,cap=cap,processes=g[0]["processes"],
                            batch_median_s=round(median(wall),5),min_s=round(min(wall),5),
                            max_s=round(max(wall),5),jobs_per_s=round(18/median(wall),4),
                            speed_over_serial_paired_median=round(median(speed),5),
                            paired_min=round(min(speed),5),paired_max=round(max(speed),5),
                            service_cpu_median_s=round(median(b["service_cpu_ns"] for b in g)/1e9,5),
                            setup_warm_median_s=round(median(b["warm_setup_ns"] for b in g)/1e9,5),
                            max_sum_worker_peak_MiB=round(max(b["rss_sum_bytes"] for b in g)/2**20,3)))
    table("summary.tsv",summary)
    for bound in (32,48,64):
        fit=[r for r in summary if r["max_sum_worker_peak_MiB"]<=bound]
        best=min(fit,key=lambda r:r["batch_median_s"])
        print("Observed cap",bound,"MiB:",best["arm"],best["mode"],best["cap"],best["jobs_per_s"],"jobs/s")
    print("540 scored calls, 48 warm calls, 1176 A4 verdicts and nine optimal assignment certificates verified")


if __name__=="__main__":
    main()
