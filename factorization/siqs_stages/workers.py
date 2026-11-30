"""Compare single-input latency under one or two TIFA workers."""
import argparse
from collections import Counter, defaultdict
import json
import random
from statistics import mean, median
import compare
from compare import HERE, STOCK, cases, freeze, read_rows, save_rows, sha
from compare_results import bounds, interval_sets

AREAS = ("stock", "retained", "paired")
CONFIG = {name+str(cap): (compare.ARMS[name] if cap==1 else STOCK.parent/"paired_threads"/name)
          for name in AREAS for cap in (1,2)}
ROTS = range(len(CONFIG))
PINS = HERE/"worker_pins.json"


def cohort():
    return {i:c for i,c in cases().items() if i[0] in "mn" and int(i.split("-")[-1])<4}


def order(group, rot):
    ids=sorted(group)
    random.Random(f"siqs-workers-ids/{rot}").shuffle(ids)
    for i in ids:
        mix=list(CONFIG)
        random.Random("siqs-workers-arms/"+i).shuffle(mix)
        for arm in mix[rot:]+mix[:rot]:
            yield i,arm


def design():
    assert len(cohort())==32
    return dict(ids=sorted(cohort()), rounds=list(ROTS),
                sha256={str(p):sha(p) for p in (*CONFIG.values(),HERE/"worker_protocol.md",
                       HERE/"workers.py",HERE/"comparison_pins.json",HERE/"paired_threads.py")})


def run():
    group=cohort()
    # The selected library determines its own worker budget through native TIFA options.
    # The common outer solver makes one TIFA call and keeps its fallback single-threaded.
    compare.ARMS.update(CONFIG)
    for rot in ROTS:
        data=[]
        for slot,(i,arm) in enumerate(order(group,rot)):
            data.append(compare.request(group[i],arm,rot,slot))
        save_rows(HERE/f"worker_{rot}.tsv.gz",data)
        print(rot,Counter(r["status"] for r in data),flush=True)


def analyze():
    group=cohort()
    rows=defaultdict(list)
    count=Counter()
    for rot in ROTS:
        observations=read_rows(HERE/f"worker_{rot}.tsv.gz")
        assert len(observations)==len(CONFIG)*len(group)
        for slot,(r,(i,arm)) in enumerate(zip(observations,order(group,rot),strict=True)):
            assert (r["id"],r["arm"],int(r["rot"]),int(r["slot"]))==(i,arm,rot,slot)
            assert r["status"] in ("ok","timeout","failure")
            count[r["status"]]+=1
            if r["status"]=="ok":
                assert r["vector"]==group[i]["factors"] and int(r["a4_calls"])==len(r["vector"].split(","))
                count["A4"]+=int(r["a4_calls"])
                count["fallbacks"]+=int(r["fallbacks"])
            rows[i,arm].append(r)
    for g in rows.values():
        assert sorted(int(r["slot"])%len(CONFIG) for r in g)==list(ROTS)
    sums=[]; contrasts=[]
    for panels in ("m","n","mn"):
        ids=sorted(i for i in group if i[0] in panels)
        means={}
        for arm in CONFIG:
            g=[r for i in ids for r in rows[i,arm]]
            statuses=Counter(r["status"] for r in g)
            values={i:bounds(rows[i,arm]) for i in ids}
            row=dict(panels=panels,arm=arm,n=len(ids),ok=statuses["ok"],timeouts=statuses["timeout"],
                     failures=statuses["failure"],mean_ms_low="NA",mean_ms_high="NA",cpu_wall="NA",max_MiB="NA")
            if not statuses["failure"]:
                row["mean_ms_low"],row["mean_ms_high"]=(round(mean(v[j] for v in values.values())/1e6,6) for j in (0,1))
            if statuses["ok"]==len(g):
                means[arm]={i:v[0] for i,v in values.items()}
                med=lambda i,k: median(int(r[k]) for r in rows[i,arm])
                row["cpu_wall"]=round(sum(med(i,"cpu_ns") for i in ids)/sum(med(i,"native_ns") for i in ids),4)
                row["max_MiB"]=round(max(int(r["peak_bytes"]) for r in g)/2**20,4)
            sums.append(row)
        pairs=[(ref+str(k),"paired"+str(k)) for ref in ("stock","retained") for k in (1,2)]
        pairs.extend((name+"1",name+"2") for name in AREAS)
        for ref,cand in pairs:
            row=dict(panels=panels,reference=ref,candidate=cand,ratio="NA",lo95="NA",hi95="NA",wins="NA")
            if ref in means and cand in means:
                a,b=means[ref],means[cand]
                def ratio(draw):
                    return sum(a[i] for i in draw)/sum(b[i] for i in draw)
                bs=sorted(ratio(draw) for draw in interval_sets(ids))
                row.update(ratio=round(ratio(ids),6),lo95=round(bs[124],6),hi95=round(bs[4874],6),
                           wins=sum(a[i]>b[i] for i in ids))
            contrasts.append(row)
    save_rows(HERE/"worker_summary.tsv",sums)
    save_rows(HERE/"worker_ratios.tsv",contrasts)
    (HERE/"worker_audit.json").write_text(json.dumps(count,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","run","analyze"))
    action=p.parse_args().action
    if action=="freeze":freeze(PINS,design())
    else:
        assert json.loads(PINS.read_text())==design()
        (run if action=="run" else analyze)()
