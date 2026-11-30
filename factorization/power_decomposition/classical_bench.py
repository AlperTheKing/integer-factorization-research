"""Matched stock small-factor probes on the two previously measured populations."""
from collections import defaultdict
import os
import random
import statistics
import subprocess
from classical_build import LIB as NATIVE
from residue_bench import HERE, SEEDS, DRIVER, RUST, A4, LIB
from study import save_rows, read_rows, sha, freeze
from witness_analysis import draw_totals

METHODS=("parifull","trial","flinttrial","res1","res2","resimage","brent","ecm")
FAMILIES=("fresh","repeated","above","constructive")
ROTATIONS=3


def main():
    sources=(DRIVER,RUST,A4,LIB,NATIVE,HERE/"classical_bench.py",HERE/"classical.md",
             *(HERE/f"{p}_inputs.tsv.gz" for p in SEEDS))
    freeze(HERE/"classical_pins.json",dict(sha256={f.name:sha(f.read_bytes()) for f in sources},methods=METHODS))
    for name,seed in SEEDS.items():
        cases=[r for r in read_rows(HERE/f"{name}_inputs.tsv.gz") if r["family"] in FAMILIES]
        assert len(cases)==80
        calls=[]; blocks=[]
        for rot in range(ROTATIONS):
            rng=random.Random(f"pow-classical/{seed}/{rot}")
            warm,formal=([c for c in cases if c["role"]==r] for r in ("warm","formal"))
            rng.shuffle(warm);rng.shuffle(formal)
            stream=warm+formal
            data="".join(c["n_hex"]+"\n" for c in stream)
            roster=list(METHODS);rng.shuffle(roster)
            for method in roster:
                native=method in ("brent","ecm")
                token={"brent":"res1","ecm":"res2"}.get(method,method)
                env={**os.environ,"RESIDUE_LIB":str(NATIVE if native else LIB),
                     "PROBE_ROTATION_SEED":str(seed+rot*5689)}
                proc=subprocess.run([str(DRIVER),token,"1",str(RUST),str(A4)],input=data,
                    text=True,capture_output=True,env=env,check=True,timeout=240)
                a,*out,z=proc.stdout.splitlines()
                _,setup,initial=a.split("\t");_,peak=z.split("\t")
                blocks.append(dict(rotation=rot,method=method,setup_ns=setup,initial_rss=initial,peak_rss=peak))
                for line,c in zip(out,stream,strict=True):
                    tag,wall,cpu,stage,factor,a4,e,nchecks,vector,attempt,hx,search,pieces=line.split("\t")
                    assert tag=="row" and vector==c["factors"] and int(nchecks)==len(vector.split(","))
                    assert int(wall)>0 and int(e)==1 and int(attempt)==int(method!="parifull")
                    d=int(hx,16);n=int(c["n_hex"],16)
                    assert not d or (1<d<n and n%d==0)
                    assert bool(d)==bool(int(pieces))
                    calls.append(dict(id=c["id"],role=c["role"],family=c["family"],method=method,
                        rotation=rot,wall_ns=wall,cpu_ns=cpu,search_ns=search,stage_ns=stage,
                        factor_ns=factor,a4_ns=a4,calls=nchecks,divisor_hex=hx,output_sha256=sha(vector.encode())))
            print(name,"classical rotation",rot+1,flush=True)
        save_rows(HERE/f"{name}_classical_calls.tsv.gz",calls)
        save_rows(HERE/f"{name}_classical_blocks.tsv",blocks)
        summarize(name,cases,calls,blocks)


def summarize(name,cases,calls,blocks):
    series=defaultdict(list)
    for r in calls:
        series[r["id"],r["method"]].append(r)
    med={}
    for (ident,method),xs in series.items():
        assert sorted(r["rotation"] for r in xs)==list(range(ROTATIONS))
        med[ident,1,method]={m:statistics.median(int(r[m+"_ns"]) for r in xs)
                             for m in ("wall","search","stage","factor","a4","cpu")}
    summary=[];ratios=[]
    for family in FAMILIES:
        inputs=[r for r in cases if r["family"]==family and r["role"]=="formal"]
        # Reuse the same stratified bootstrap with the full follow-up roster.
        boots=draw_totals("classical-"+name,family,inputs,med,1,METHODS)
        for method in METHODS:
            zs=[r for c in inputs for r in series[c["id"],method]]
            bs=[r for r in blocks if r["method"]==method]
            s=dict(family=family,method=method,inputs=len(inputs),calls=len(zs),
                   hits=sum(int(r["divisor_hex"],16)>0 for r in zs),
                   setup_ms=round(statistics.median(int(r["setup_ns"]) for r in bs)/1e6,6),
                   peak_MiB=round(max(int(r["peak_rss"]) for r in bs)/2**20,6))
            for m in ("wall","search","stage","factor","a4","cpu"):
                s[m+"_us"]=round(statistics.mean(med[c["id"],1,method][m] for c in inputs)/1000,6)
            summary.append(s)
            if method!="resimage":
                a,b=([med[c["id"],1,k]["wall"] for c in inputs] for k in (method,"resimage"))
                samples=sorted(x/y for x,y in zip(boots[method],boots["resimage"]))
                ratios.append(dict(family=family,reference=method,candidate="resimage",
                    ratio=round(sum(a)/sum(b),6),low95=round(samples[124],6),high95=round(samples[4874],6)))
    save_rows(HERE/f"{name}_classical_summary.tsv",summary)
    save_rows(HERE/f"{name}_classical_ratios.tsv",ratios)


if __name__=="__main__":
    main()
