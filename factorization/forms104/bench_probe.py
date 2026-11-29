"""Run and reconcile the standalone initial-split probes against complete-service timings."""
import argparse
import csv
import io
from pathlib import Path
from statistics import mean, median
import subprocess
import sys

from bench_inputs import SEEDS


def records(path):
    with path.open() as f:
        return list(csv.DictReader((s for s in f if not s.startswith("#")),delimiter="\t"))


def timings(paths):
    data={}
    for index,path in enumerate(paths):
        rows=records(path)
        if len(rows)!=32*3*3*17 or {int(row["seed"]) for row in rows}!=set(SEEDS[index*3:index*3+3]):
            raise ValueError("unexpected cohort")
        for row in rows:
            n=int(row["n_hex"],16)
            key=(index,int(row["seed"]),row["panel"],int(row["input_id"]))
            prev,methods=data.setdefault(n,(key,{}))
            method=int(row["method_id"])
            if prev!=key or method in methods:
                raise ValueError("duplicate input or measurement")
            sample=list(map(int,row["wall_ns"].split(",")))
            if len(sample)!=6 or min(sample)<=0:
                raise ValueError("invalid timing samples")
            methods[method]=(row["method"],median(sample)/1000)
    if len(data)!=576 or any(set(methods)!=set(range(17)) for _,methods in data.values()):
        raise ValueError("incomplete timing files")
    return data


def evidence(data,manifest,rows):
    factors={(int(r["seed"]),int(r["id"])):(int(r["n_hex"],16),int(r["p_hex"],16),int(r["q_hex"],16))
             for r in records(manifest)}
    if len(factors)!=192:
        raise ValueError("incomplete two-prime manifest")
    lookup={}
    residuals={}
    for r in rows:
        n,rem,d=(int(r[c],16) for c in ("n_hex","residual_hex","divisor_hex"))
        m=int(r["branch"])
        elapsed=int(r["stage_ns"])
        k,methods=data[n]
        if residuals.setdefault(n,rem)!=rem or (n,m) in lookup:
            raise ValueError("inconsistent residual or duplicate case")
        if (rem and (rem<=2**64-1 or n%rem)) or d and (d<=1 or d>=rem or rem%d) or elapsed<0 or (not rem and elapsed):
            raise ValueError("invalid eligibility, timing or split")
        if k[2]=="two-prime":
            expected,p,q=factors[k[1],k[3]]
            if expected!=n or p*q!=n or rem!=n or (d and d not in (p,q)):
                raise ValueError("independent semiprime labels disagree")
        lookup[n,m]=(d,elapsed/1000)
    for n,(k,methods) in data.items():
        branches=range(9) if k[2]!="two-prime" else (*range(9),*range(100,108),*range(200,204))
        if {m for nn,m in lookup if nn==n}!=set(branches):
            raise ValueError("missing or unexpected probes")
        ds=[lookup[n,j][0] for j in range(9)]
        if ds[0]!=ds[1] or ds[1]!=ds[8]:
            raise ValueError("matched engines or fallback variants disagree")
        if k[2]=="two-prime":
            if (ds[1]!=lookup[n,100][0] or ds[5]!=(lookup[n,100][0] or lookup[n,101][0]) or
                ds[6]!=next((lookup[n,j][0] for j in (100,102,104,106) if lookup[n,j][0]),0) or
                ds[7]!=lookup[n,200][0]):
                raise ValueError("initial probe disagrees with multi-attempt schedule")
    return lookup,residuals


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("primary","replication","manifest","raw"):
        ap.add_argument(name,type=Path)
    ap.add_argument("--probe",type=Path,help="run the native probe and write raw TSV")
    args=ap.parse_args()
    data=timings([args.primary,args.replication])
    if args.probe:
        commands="".join(f"{n:x} {int(k[2]=='two-prime')}\n" for n,(k,_) in data.items())
        run=subprocess.run([str(args.probe.resolve())],input=commands,capture_output=True,text=True,check=True)
        raw=csv.DictReader((line for line in io.StringIO(run.stdout) if not line.startswith("#")),delimiter="\t")
        rows=list(raw)
        evidence(data,args.manifest,rows)
        with args.raw.open("w") as dest:
            cols=["cohort","seed","panel","input_id",*raw.fieldnames]
            writer=csv.DictWriter(dest,fieldnames=cols,delimiter="\t",lineterminator="\n")
            writer.writeheader()
            for row in rows:
                cohort,seed,population,i=data[int(row["n_hex"],16)][0]
                writer.writerow(dict(row,cohort=cohort+1,seed=seed,panel=population,input_id=i))
    rows=records(args.raw)
    lookup,residuals=evidence(data,args.manifest,rows)
    for row in rows:
        n=int(row["n_hex"],16)
        cohort,seed,population,i=data[n][0]
        if (int(row["cohort"]),int(row["seed"]),row["panel"],int(row["input_id"]))!=(cohort+1,seed,population,i):
            raise ValueError("incorrect probe label")
    print("# Stage time is one separate wall-clock observation per eligible input. Full-service controls use their six-sample median.")
    print("cohort","panel","branch","inputs","eligible","splits","stage_us_eligible","fallback_us","service_us",
          "free_hits_us","fallback/free",sep="\t")
    for cohort in (0,1):
        for group in ("uniform","three-prime","two-prime","pooled"):
            ns=[n for n,(k,_) in data.items() if k[0]==cohort and (k[2]==group or group=="pooled")]
            eligible=[n for n in ns if residuals[n]]
            sets=[(m,[m]) for m in range(9)]
            sets.append(("union-services",list(range(9))))
            if group=="two-prime":
                sets.extend([("all-k-g",[100+j for j in range(8)]),
                             ("all-k-mix",[200+j for j in range(4)]),
                             ("union-extended",[*range(9),*range(100,108),*range(200,204)])])
            for tag,branches in sets:
                baseline=7 if tag==8 else 6
                hits={n for n in ns if any(lookup[n,m][0] for m in branches)}
                base=mean(data[n][1][baseline][1] for n in ns)
                left=sum(data[n][1][baseline][1] for n in ns if n not in hits)/len(ns)
                if isinstance(tag,int):
                    stage=f"{mean(lookup[n,tag][1] for n in eligible):.3f}" if eligible else "-"
                    service=f"{mean(data[n][1][tag+8][1] for n in ns):.3f}"
                    label=data[ns[0]][1][tag+8][0]
                else:
                    stage=service="-"
                    label=tag
                print(cohort+1,group,label,len(ns),len(eligible),len(hits),stage,f"{base:.3f}",service,
                      f"{left:.3f}",f"{base/left:.4f}" if left else "unbounded",sep="\t")


if __name__=="__main__":
    main()
