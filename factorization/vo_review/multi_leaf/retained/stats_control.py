"""Pair the frozen retained candidate with stock VO with and without native counters."""
import argparse
import ctypes as C
import json
from itertools import permutations
from pathlib import Path
import random
from statistics import mean, median
from time_fixture import HERE, Api, bind, measure, read_tsv, write_tsv

ARMS = ("stock","stats_stock","retained")
ORDERS = tuple(permutations(ARMS))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in (*ARMS,"a4"):
        ap.add_argument("--"+name,required=True,type=Path)
    args=ap.parse_args()
    cases=read_tsv(HERE.parent/"inputs.tsv")
    apis={name:Api(getattr(args,name)) for name in ARMS}
    a4=bind(C.CDLL(str(args.a4.resolve())),"a4pair_verdict",[C.c_uint64,C.c_uint64],C.c_int)
    calls=[]
    def run(c,arm):
        idx,k,n=int(c["idx"]),int(c["k"]),int(c["n"])
        labels=sorted(int(c[key]) for key in ("p0","p1","p2","p3") if c[key])
        values,vs,_,ok,split,full=measure(apis[arm],arm,idx,n,a4)
        if not ok or labels!=values or any(v not in (1,2) for v in vs):
            raise ValueError((idx,arm,values,vs))
        return dict(idx=idx,k=k,panel=c["panel"],arm=arm,extract_ns=split,full_ns=full,
                    values=",".join(map(str,values)),a4=",".join(map(str,vs)))
    try:
        for c in (cases[0],cases[6]):
            for arm in ARMS:
                run(c,arm)
        for rep in range(6):
            order=cases.copy()
            random.Random(971860+rep).shuffle(order)
            for c in order:
                # All six permutations for each input over six repetitions.
                arms=ORDERS[(rep+int(c["idx"]))%6]
                for slot,arm in enumerate(arms):
                    calls.append(dict(rep=rep,slot=slot,**run(c,arm)))
    finally:
        for api in apis.values():
            api.close()
    write_tsv(HERE/"stats_calls.tsv",calls)
    summary={}
    for k in (3,4):
        groups=[[int(c["idx"]) for c in cases if int(c["k"])==k and c["panel"]==tag] for tag in ("a","b")]
        ids=groups[0]+groups[1]
        med={(i,arm):median(r["full_ns"] for r in calls if r["arm"]==arm and r["idx"]==i) for i in ids for arm in ARMS}
        def ratio(sample,first,second):
            return sum(med[i,first] for i in sample)/sum(med[i,second] for i in sample)
        out={"means_ms":{arm:mean(med[i,arm] for i in ids)/1e6 for arm in ARMS}}
        for first,second in (("stats_stock","stock"),("stock","retained"),("stats_stock","retained")):
            rng=random.Random(k+394532)
            dist=sorted(ratio(rng.choices(groups[0],k=6)+rng.choices(groups[1],k=6),first,second) for _ in range(10000))
            out[first+"_over_"+second]={"ratio":ratio(ids,first,second),"paired95":[dist[249],dist[9749]]}
        summary[k]=out
    (HERE/"stats_summary.json").write_text(json.dumps(summary,indent=2)+"\n")


if __name__=="__main__":
    main()
