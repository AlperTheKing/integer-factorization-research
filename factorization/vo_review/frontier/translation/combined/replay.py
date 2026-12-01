"""Complete-service comparison on the fixed earlier 120-input width panel."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
import random
from statistics import mean, median, quantiles
import sys

HERE = Path(__file__).resolve().parent
JOIN = HERE.parents[2]/"width130/join"
sys.path.insert(0,str(JOIN/"bench"))
import timing
from release import release_arm

ARMS = ("join052_character","join052","tifa052","vo_default")
WIDTHS = timing.WIDTHS
SEED = 0x7F37D14A
REPS = 4


def opens(arm,args):
    if arm == "join052_character":
        receipt = json.loads((HERE/"build.json").read_text())
        if timing.digest(args.character) != receipt["dylib_sha256"]:
            raise ValueError("combined library digest changed")
        return timing.api.Api(args.character)
    return release_arm(arm,args.stock,args.native,None)


def time_trials(args):
    timing.check_selection()
    panel = timing.fixtures()
    measured = [r for r in panel if r["split"]=="holdout"]
    if len(measured)!=120 or panel[0]["split"]!="warm":
        raise ValueError("previous panel has changed")
    a4 = timing.load_a4(args.a4)
    outputs = []
    services = {}
    try:
        for arm in ARMS:
            services[arm] = opens(arm,args)
            if services[arm].extract(len(panel),False) or not timing.measured(services[arm],arm,panel[0],a4)["ok"]:
                raise ValueError(("fixture guard or warm-up failed",arm))
        for rep in range(REPS):
            seq = measured.copy()
            random.Random(SEED+rep).shuffle(seq)
            for r in seq:
                idx = int(r["idx"])
                base = list(ARMS)
                random.Random(SEED+113*idx).shuffle(base)
                for pos,offset in enumerate((0,1,3,2)):
                    arm = base[(offset+rep)%len(base)]
                    result = timing.measured(services[arm],arm,r,a4)
                    outputs.append(dict(idx=idx,width=int(r["width"]),rep=rep,position=pos,arm=arm,**result))
    finally:
        for svc in services.values():
            svc.close()
    timing.write_table(HERE/"calls.tsv.gz",outputs,compress=True)
    if not all(r["ok"] for r in outputs):
        raise ValueError("timed outputs failed verification")


def analyze():
    labels={int(r["idx"]):r for r in timing.fixtures() if r["split"]=="holdout"}
    values=defaultdict(dict)
    with gzip.open(HERE/"calls.tsv.gz","rt") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            idx, rep, arm = int(r["idx"]), int(r["rep"]), r["arm"]
            expected = labels[idx]
            k=(idx,arm)
            if (arm not in ARMS or rep not in range(REPS) or rep in values[k] or r["ok"]!="1"
                or r["width"]!=expected["width"] or r["values"]!=expected["p"]+","+expected["q"]
                or not set(r["a4"].split(",")) <= {"1","2"} or len(r["a4"].split(","))!=2):
                raise ValueError(("invalid repeated observation",r))
            values[k][rep]=int(r["service_ns"])
    if len(values)!=120*len(ARMS) or any(len(s)!=REPS or min(s.values())<=0 for s in values.values()):
        raise ValueError("incomplete timed output")
    cells={k:median(s.values()) for k,s in values.items()}
    widths={w:[i for i,r in labels.items() if int(r["width"])==w] for w in WIDTHS}
    if any(len(v)!=20 for v in widths.values()):
        raise ValueError("unequal width groups")
    rng=random.Random(SEED+991)
    refarms=("join052","tifa052","vo_default")
    summary=[]; paired=[]
    for w in (*WIDTHS,"all"):
        groups=list(widths.values()) if w=="all" else [widths[w]]
        ids=[i for g in groups for i in g]
        for arm in ARMS:
            summary.append(dict(width=w,inputs=len(ids),arm=arm,mean_input_median_ms=f"{mean(cells[i,arm] for i in ids)/1e6:.7f}"))
        intervals=[[] for _ in refarms]
        for _ in range(10000):
            sample=[i for group in groups for i in rng.choices(group,k=len(group))]
            base=sum(cells[i,ARMS[0]] for i in sample)
            for j,arm in enumerate(refarms):
                intervals[j].append(sum(cells[i,arm] for i in sample)/base)
        for j,arm in enumerate(refarms):
            cuts=quantiles(intervals[j],n=40,method="inclusive")
            ratio=sum(cells[i,arm] for i in ids)/sum(cells[i,ARMS[0]] for i in ids)
            paired.append(dict(width=w,inputs=len(ids),control=arm,candidate=ARMS[0],ratio=f"{ratio:.6f}",
                               ci_low=f"{cuts[0]:.6f}",ci_high=f"{cuts[-1]:.6f}",
                               candidate_faster=sum(cells[i,ARMS[0]]<cells[i,arm] for i in ids)))
    timing.write_table(HERE/"summary.tsv",summary)
    timing.write_table(HERE/"ratios.tsv",paired)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("time","analyze"))
    for n in ("native","stock","a4","character"): p.add_argument("--"+n,type=Path)
    args=p.parse_args()
    if args.action=="time": time_trials(args)
    else: analyze()
