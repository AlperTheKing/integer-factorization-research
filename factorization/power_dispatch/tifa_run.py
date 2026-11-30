"""Supplementary matched stock TIFA/normal PARI complete benchmark of uniform K/L."""
from collections import Counter, defaultdict
import argparse
import json
import math
import os
from pathlib import Path
import random
from statistics import mean, median
import subprocess
import tempfile
import time

from ordinary import SEEDS, WIDTHS, read_rows, save_rows, freeze
from bench import A4, RUST, RESIDUAL, sha
from tifa_build import HERE, BINARY, ident
from tifa_check import METHODS, validate
from flint_subset import line_until

ROTS = range(3)
CAP = 3_000_000_000
PINS = HERE/"tifa_pins.json"


def design():
    paths=[HERE/n for n in ("tifa_build.json","tifa_check.py","tifa_check.json","tifa_backend.c",
                            "tifa_build.py","tifa_protocol.md","tifa_run.py","ordinary_design.json")]
    assert json.loads((HERE/"tifa_build.json").read_text())["driver_hash"]==ident(BINARY)
    return dict(seeds=SEEDS,methods=METHODS,rotations=list(ROTS),deadline_ns=CAP,draws_per_width=8,
                sha256={p.name:ident(p) for p in [*paths,BINARY,RUST,A4,RESIDUAL]})


def inputs(panel):
    cases=read_rows(HERE/f"{panel}_inputs.tsv.gz")
    formal={r["id"]:r for r in cases if r["role"]=="formal"}
    assert set(formal)=={f"{panel}-{w}-{i}" for w in WIDTHS for i in range(8)}
    return formal


def manifest():
    config=design()
    assert config==json.loads((HERE/"tifa_design.json").read_text())
    old=json.loads((HERE/"ordinary_pins.json").read_text())["sha256"]
    for p in (RUST,A4,RESIDUAL,*(HERE/f"{k}_inputs.tsv.gz" for k in SEEDS)):
        assert old[str(p)]==ident(p)
    return dict(design=config,ordinary_pins=ident(HERE/"ordinary_pins.json"),
                inputs={k:ident(HERE/f"{k}_inputs.tsv.gz") for k in SEEDS})


def schedule(panel, r):
    todo=[(i,m) for i in sorted(inputs(panel)) for m in METHODS]
    random.Random(f"general-TIFA-uniform/{SEEDS[panel]}/{r}").shuffle(todo)
    return todo


def request(c, method, rot, slot, panel):
    seed=SEEDS[panel]+5689*rot
    info=dict(id=c["id"],width=c["bits"],method=method,rotation=rot,slot=slot,seed=seed,
              status="",err="",external_ns="",native_ns="",cpu_ns="",search_ns="",factor_ns="",a4_ns="",
              setup_ns="",launch_warm_ns="",initial_rss="",peak_rss="",A4="",digest="",tifa_calls="",
              fallback_calls="",probe_divisor="",pieces="")
    env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL),PROBE_ROTATION_SEED=str(seed))
    with tempfile.TemporaryFile() as errors:
        start_up=time.perf_counter_ns()
        proc=subprocess.Popen([str(BINARY),METHODS[method],"1",str(RUST),str(A4)],env=env,stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,stderr=errors,bufsize=0)
        try:
            setup,_=line_until(proc.stdout,start_up+20_000_000_000)
            assert len(setup)==3 and setup[0]=="setup"
            info["setup_ns"],info["initial_rss"]=map(int,setup[1:])
            proc.stdin.write(b"3\n")
            warm,end=line_until(proc.stdout,time.perf_counter_ns()+20_000_000_000)
            validate(warm,"3^1",1,3,method)
            info["launch_warm_ns"]=end-start_up
            b=(c["n_hex"]+"\n").encode()
            start=time.perf_counter_ns()
            assert proc.stdin.write(b)==len(b)
            try: x,end=line_until(proc.stdout,start+CAP)
            except TimeoutError:
                info.update(status="timeout",external_ns=CAP)
                return info
            dt=end-start
            proc.stdin.close()
            rss,_=line_until(proc.stdout,time.perf_counter_ns()+10_000_000_000)
            assert rss[0]=="rss" and proc.wait(timeout=10)==0
            validate(x,c["factors"],int(c["max_exponent"]),int(c["n_hex"],16),method)
            assert 0<int(x[1])<=dt
            info.update(status="ok",external_ns=dt,native_ns=x[1],cpu_ns=x[2],search_ns=x[11],
                        factor_ns=x[4],a4_ns=x[5],peak_rss=rss[1],A4=x[7],digest=sha(x[8].encode()),
                        tifa_calls=x[13],fallback_calls=x[14],probe_divisor=x[10],pieces=x[12])
        except (RuntimeError,OSError,AssertionError,TimeoutError,subprocess.SubprocessError) as e:
            errors.seek(0)
            info.update(status="failed",err=f"{type(e).__name__} {e} "+errors.read(256).decode(errors="replace").replace("\n"," "))
        finally:
            if proc.poll() is None:proc.kill()
            proc.wait()
            if not proc.stdin.closed:proc.stdin.close()
            proc.stdout.close()
    return info


def run(panel):
    cases=inputs(panel)
    rows=[]
    for rot in ROTS:
        for idx,(ident,m) in enumerate(schedule(panel,rot)):
            rows.append(request(cases[ident],m,rot,idx,panel))
        save_rows(HERE/f"tifa_{panel}_calls.tsv.gz",rows)
        print(panel,rot+1,Counter(r["status"] for r in rows),flush=True)


def analyze(panel):
    cases=inputs(panel)
    raw=read_rows(HERE/f"tifa_{panel}_calls.tsv.gz")
    groups=defaultdict(dict)
    assert len(raw)==len(cases)*len(METHODS)*len(ROTS)
    orders={rot:schedule(panel,rot) for rot in ROTS}
    for r in raw:
        rot=int(r["rotation"]); idx=int(r["slot"]);ident=r["id"]; method=r["method"]
        assert orders[rot][idx]==(ident,method) and rot not in groups[ident,method]
        c=cases[ident]
        assert int(r["width"])==int(c["bits"])
        if r["status"]=="ok":
            assert r["digest"]==sha(c["factors"].encode()) and int(r["A4"])==len(c["factors"].split(","))
        else:
            assert r["status"]=="failed" or r["status"]=="timeout" and int(r["external_ns"])==CAP
        groups[ident,method][rot]=r
    assert all(set(g)==set(ROTS) for g in groups.values())
    summary=[];ratios=[]
    contrasts=[("pari","tifa"),("residual","residual_tifa"),("pari","residual_tifa"),("tifa","residual_tifa"),("pari","residual")]
    for width in (*WIDTHS,"all"):
        ids=[i for i,c in cases.items() if width=="all" or int(c["bits"])==width]
        bounds={}; vals={}
        for m in METHODS:
            rows=[v for i in ids for v in groups[i,m].values()]
            done=[v for v in rows if v["status"]=="ok"]
            s=Counter(x["status"] for x in rows)
            stats=dict(width=width,method=m,n=len(ids),requests=len(rows),ok=s["ok"],timeouts=s["timeout"],
                       failures=s["failed"],native_ms="",external_min_ms="",external_max_ms="",
                       mean_setup_ms=round(mean(int(x["setup_ns"]) for x in rows if x["setup_ns"])/1e6,6),
                       mean_launch_warm_ms=round(mean(int(x["launch_warm_ns"]) for x in rows if x["launch_warm_ns"])/1e6,6),
                       peak_MiB=round(max((int(x["peak_rss"]) for x in done),default=0)/2**20,5),
                       A4=sum(int(x["A4"]) for x in done),tifa_calls=sum(int(x["tifa_calls"]) for x in done),
                       fallbacks=sum(int(x["fallback_calls"]) for x in done))
            if not s["failed"]:
                y=[]
                for replacement in (CAP,math.inf):
                    y.append([median(int(r["external_ns"]) if r["status"]=="ok" else replacement for r in groups[i,m].values()) for i in ids])
                lo,hi=(mean(x) for x in y)
                stats.update(external_min_ms=round(lo/1e6,6),external_max_ms=round(hi/1e6,6))
                bounds[m]=lo,hi
                if not s["timeout"]:
                    stats["native_ms"]=round(mean(median(int(r["native_ns"]) for r in groups[i,m].values()) for i in ids)/1e6,6)
                    vals[m]=dict(zip(ids,y[0]))
            summary.append(stats)
        strata=[[i for i in ids if int(cases[i]["bits"])==w] for w in WIDTHS]
        rng=random.Random(f"tifa-paired-uniform/{panel}/{width}")
        draws=[[rng.choice(group) for group in strata for _ in group] for _ in range(5000)]
        for a,b in contrasts:
            row=dict(width=width,reference=a,candidate=b,n=len(ids),ratio_min="",ratio_max="",lo95="",hi95="",wins="")
            if a in bounds and b in bounds:
                low=bounds[a][0]/bounds[b][1]
                high=bounds[a][1]/bounds[b][0]
                row.update(ratio_min=round(low,6),ratio_max=round(high,6))
            if a in vals and b in vals:
                aa,bb=vals[a],vals[b]
                paired=sorted(sum(aa[i] for i in draw)/sum(bb[i] for i in draw) for draw in draws)
                row.update(lo95=round(paired[124],6),hi95=round(paired[4874],6),wins=sum(aa[i]>bb[i] for i in ids))
            ratios.append(row)
    save_rows(HERE/f"tifa_{panel}_summary.tsv",summary)
    save_rows(HERE/f"tifa_{panel}_ratios.tsv",ratios)
    print(panel,[(r["method"],r["external_min_ms"],r["external_max_ms"],r["timeouts"],r["failures"])
                 for r in summary if r["width"]=="all"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("design","freeze","k","l","analyze"))
    action=parser.parse_args().action
    if action=="design":freeze(HERE/"tifa_design.json",design())
    elif action=="freeze":freeze(PINS,manifest())
    else:
        assert manifest()==json.loads(PINS.read_text())
        if action=="analyze":
            for p in SEEDS: analyze(p)
        else:run(action)
