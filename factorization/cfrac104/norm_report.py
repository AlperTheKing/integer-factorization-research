"""Validate and summarize the k=1 norm-panel timing log."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean,median
from bench_report import records,ratio_interval


POLICIES = [(0,0,0)]*5 + [(64,16,0),(64,16,1),(64,16,2),(256,16,0),
                           (256,16,2),(256,64,0),(256,64,2)]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs",type=Path)
    ap.add_argument("timings",type=Path)
    args=ap.parse_args()
    inputs={int(r["n_hex"],16):r for r in records(args.inputs)}
    assert len(inputs)==132
    data=defaultdict(dict)
    for r in records(args.timings):
        n=int(r["n_hex"],16)
        expected=inputs[n]
        assert all(r[k]==expected[k] for k in ("bits","id","seed"))
        p,q=(int(expected[k],16) for k in ("p_hex","q_hex"))
        m=int(r["method"])
        assert p*q==n and m in range(len(POLICIES)) and n not in data[m]
        radius,count,family=(int(r[k]) for k in ("bound","limit","mode"))
        assert (radius,count,family)==POLICIES[m]
        factor=int(r["divisor_hex"],16)
        assert factor in (0,p,q)
        steps,polys=int(r["steps"]),int(r["k0"])
        assert polys<=count and steps==polys*(2*radius+1)
        assert not count or factor or polys==count
        counters=Counter({name:int(r[key]) for name,key in
                          (("positions","steps"),("smooth","smooth"),("partial","partials"),
                           ("pairs","paired"),("dependencies","dependencies"),
                           ("duplicates","cross_pairs"),("drops","cross_dependencies"))})
        wall,cpu=(list(map(int,r[k].split(","))) for k in ("wall_ns","cpu_ns"))
        assert len(wall)==len(cpu)==6 and min(wall+cpu)>0
        data[m][n]=median(wall)/1000,median(cpu)/1000,bool(factor),counters
    assert len(data)==12 and all(set(x)==set(inputs) for x in data.values())
    print("group","method","n","hits","wall_us","cpu_us","matched_us","control/method","lo95","hi95",
          "free_hit_model_us","control/free","positions","smooth","partials","pairs","dependencies","duplicates","drops",sep="\t")
    for group in ("all","104801","104803","72-79","80-87","88-95","96-104"):
        ns=[n for n,r in inputs.items() if group=="all" or r["seed"]==group or
            "-" in group and int(group.split("-")[0])<=int(r["bits"])<=int(group.split("-")[1])]
        baseline=[data[0][n][0] for n in ns]
        for m in range(12):
            wall=[data[m][n][0] for n in ns]
            cpu=[data[m][n][1] for n in ns]
            hits=[data[m][n][2] for n in ns]
            free=mean(0 if h else t for h,t in zip(hits,baseline))
            lo,hi=ratio_interval(baseline,wall)
            counts=sum((data[m][n][3] for n in ns),Counter())
            print(group,m,len(ns),sum(hits),f"{mean(wall):.3f}",f"{mean(cpu):.3f}",f"{mean(baseline):.3f}",
                  f"{mean(baseline)/mean(wall):.4f}",f"{lo:.4f}",f"{hi:.4f}",f"{free:.3f}",
                  f"{mean(baseline)/free:.4f}" if free else "unbounded",
                  *(counts[k] for k in ("positions","smooth","partial","pairs","dependencies","duplicates","drops")),sep="\t")


if __name__=="__main__":
    main()
