"""Predeclared operand-width fit from the previous crossover and embedded O/P arms."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/"siqs_stages"
ROUTES=HERE/"router_op.tsv"
FREEZE=HERE/"selection_design.json"
GRID=range(96,201,8)
POLICIES=[513,0]+[sign*t for t in GRID for sign in (1,-1)]
ARMS={513:"crossover",0:"msiqs_leaf"}
CAP=16*2**20


def read(path):
    opener=gzip.open if path.suffix==".gz" else open
    with opener(path,"rt",newline="") as f:
        return list(csv.DictReader(f,delimiter="\t"))


def tsv(name,rows):
    with (HERE/name).open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def design():
    paths=[HERE/"selection_protocol.md",Path(__file__).resolve(),*history(),PREVIOUS/"confirmation_pins.json",
           PREVIOUS/"confirmation_inputs.tsv.gz"]
    return dict(candidates=POLICIES,minimum_per_training_panel_and_arm=3,
                minimum_pooled_time_reduction=.01,cap_bytes=CAP,
                primary_loss="equally weighted per-input median external_ns",
                sha256={p.name:digest(p) for p in paths})


def history():
    return [PREVIOUS/f"confirmation_{i}.tsv.gz" for i in range(4)]


def endpoint(t,bits):
    embedded=bits>=t if t>=0 else bits<-t
    return 0 if bits<=512 and embedded else 513


def load():
    group={c["id"]:c for c in read(PREVIOUS/"confirmation_inputs.tsv.gz")}
    times=defaultdict(list)
    for n,file in enumerate(history()):
        for row in read(file):
            if row["arm"] not in ARMS.values():
                continue
            assert int(row["rot"])==n and row["status"]=="ok",row
            i=row["id"]
            assert row["digest"]==sha256(group[i]["factors"].encode()).hexdigest()
            assert int(row["a4_calls"])==len(group[i]["factors"].split(","))
            arm=next(t for t,name in ARMS.items() if name==row["arm"])
            times[i,arm].append((int(row["external_ns"]),int(row["peak_bytes"])))
    assert len(group)==64 and len(times)==128 and all(len(v)==4 for v in times.values())
    observations={k:(median(t for t,rss in v),max(rss for t,rss in v)) for k,v in times.items()}
    traces={}
    for row in read(ROUTES):
        i=row["id"]; t=int(row["router_threshold"])
        assert i in group and t in ARMS and (i,t) not in traces
        assert row["n_hex"]==group[i]["n_hex"]
        widths=tuple(int(x) for x in row["operand_bits"].split(",") if x)
        operands=tuple(int(x,16) for x in row["operand_hex"].split(",") if x)
        assert tuple(n.bit_length() for n in operands)==widths
        assert len(widths)==int(row["entered"])
        traces[i,t]=operands
    for i in group:
        assert traces[i,0][:1]==traces[i,513][:1]
    return list(sorted(group)),observations,traces


def choose(i,t,traces):
    operands=traces[i,513]
    if not operands:
        return 513
    arm=endpoint(t,operands[0].bit_length())
    if any(endpoint(t,n.bit_length())!=arm for n in traces[i,arm]):
        return None
    return arm


def score(ids,t,data,traces):
    picked={i:choose(i,t,traces) for i in ids}
    support=Counter((i[0],arm) for i,arm in picked.items() if traces[i,513] and arm is not None)
    ok=all(arm is not None for arm in picked.values())
    enough=t in ARMS or all(support[p,arm]>=3 for p in set(i[0] for i in ids) for arm in ARMS)
    r=dict(threshold=t,requests=len(ids),no_leaf=sum(not traces[i,513] for i in ids),
           leaf_embedded=sum(v for (p,a),v in support.items() if a==0),
           leaf_crossover=sum(v for (p,a),v in support.items() if a==513),
           mixed_path=sum(v is None for v in picked.values()),supported=enough,scorable=ok,
           mean_ms=None,within_16_MiB=None,peak_MiB=None)
    if ok:
        values=[data[i,arm] for i,arm in picked.items()]
        r.update(mean_ms=sum(v for v,rss in values)/len(ids)/1e6,
                 within_16_MiB=sum(rss<=CAP for v,rss in values),
                 peak_MiB=max(rss for v,rss in values)/2**20)
    return r


def first(rows):
    return min(rows,key=lambda r:(r["mean_ms"],POLICIES.index(r["threshold"])))


def fit():
    assert json.loads(FREEZE.read_text())==design()
    ids,data,traces=load()
    groups={"o":[i for i in ids if i.startswith("o-")],"p":[i for i in ids if i.startswith("p-")],"op":ids}
    lookup={p:{t:score(group,t,data,traces) for t in POLICIES} for p,group in groups.items()}
    tsv("selection_grid.tsv",[dict(panel=p,**r) for p,items in lookup.items() for r in items.values()])
    best={p:first(r for r in items.values() if r["scorable"] and r["supported"]) for p,items in lookup.items()}
    constants={p:first(items[t] for t in ARMS) for p,items in lookup.items()}
    emp=best["op"]["threshold"]
    direction=lambda t: 0 if t in ARMS else (1 if t>=0 else -1)
    transfer=[]
    for p,h in (("o","p"),("p","o")):
        t=best[p]["threshold"]; r=lookup[h][t]; ref=constants[h]
        transfer.append(dict(training=p,held=h,threshold=t,held_ms=r["mean_ms"],
                             held_best_constant=ref["threshold"],held_constant_ms=ref["mean_ms"],
                             held_standalone_support=r["supported"],held_scorable=r["scorable"],
                             constant_over_rule=ref["mean_ms"]/r["mean_ms"] if r["scorable"] else None))
    tsv("selection_transfer.tsv",transfer)
    reduction=1-best["op"]["mean_ms"]/constants["op"]["mean_ms"]
    gate=(emp not in ARMS and reduction>=.01 and all(direction(r["threshold"])==direction(emp)
          and r["held_scorable"] and r["constant_over_rule"]>1 for r in transfer))
    selected=emp if gate else constants["op"]["threshold"]
    admitted=[r for r in lookup["op"].values() if r["scorable"] and r["supported"] and r["within_16_MiB"]==len(ids)]
    limits=first(admitted) if admitted else None
    outcomes=[]
    for panel,group in groups.items():
        for name,t in (("crossover",513),("embedded",0),("empirical",emp),("primary",selected)):
            outcomes.append(dict(panel=panel,policy=name,**lookup[panel][t]))
        # A per-input hindsight choice is not a trainable single-threshold policy.
        oracle={i:(0 if traces[i,513] and data[i,0][0]<data[i,513][0] else 513) for i in group}
        a=lookup[panel][513].copy()
        values=[data[i,oracle[i]] for i in group]
        a.update(threshold="oracle",leaf_embedded=sum(t==0 for t in oracle.values()),
                 leaf_crossover=sum(t==513 and bool(traces[i,513]) for i,t in oracle.items()),
                 mean_ms=sum(v for v,rss in values)/len(group)/1e6,within_16_MiB=sum(rss<=CAP for v,rss in values),
                 peak_MiB=max(rss for v,rss in values)/2**20)
        outcomes.append(dict(panel=panel,policy="oracle",**a))
    tsv("selection_scores.tsv",outcomes)
    sampled=[n.bit_length() for i in ids for n in traces[i,513]]
    result=dict(rule_parameter=selected,empirical_parameter=emp,pooled_best_constant=constants["op"]["threshold"],
                adoption_gate_passed=gate,pooled_empirical_time_reduction=reduction,transfers=transfer,
                observed_16_MiB_parameter=limits["threshold"] if limits else None,
                leaf_width_min=min(sampled),leaf_width_max=max(sampled),leaf_entries=len(sampled),
                no_leaf_requests=sum(not traces[i,513] for i in ids),endpoint_sha256=digest(ROUTES),
                design_sha256=digest(FREEZE),analysis_sha256=digest(Path(__file__)))
    (HERE/"selection_fit.json").write_text(json.dumps(result,indent=2)+"\n")
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","fit"))
    if parser.parse_args().action=="freeze":
        if FREEZE.exists():
            assert json.loads(FREEZE.read_text())==design()
        else:
            FREEZE.write_text(json.dumps(design(),indent=2)+"\n")
    else:
        print(json.dumps(fit(),indent=2))
