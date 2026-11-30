"""Repeat the same 432-input end-to-end batch after deferring unused CADO setup."""
import argparse
import itertools
import random
import statistics
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batch

study = batch.study
HERE = batch.HERE
ARMS = ("eager","lazy","smallauto","retained1")
CAPS = batch.CAPS


def configuration(name, bits, plans, lazy_library):
    env=study.environment(bits)
    if name=="lazy":
        env["FACUL_LIB"]=str(lazy_library)
    return plans["expanded" if name in ("lazy","eager") else name],env


def verify_winners(cases, plans, lazy_library):
    answers={}
    rows=[]
    for bits in study.WIDTHS:
        group=[r for r in cases if int(r["bits"])==bits]
        body="".join(r["n_hex"]+"\n" for r in group)
        for name in ("eager","lazy"):
            cli,env=configuration(name,bits,plans,lazy_library)
            lines,_=study.pairproof.run_block([str(study.ENGINE),*cli],body,env)
            for case,line in zip(group,lines,strict=True):
                mode,n,p,q,wall,cpu,winner,hit=line.split()
                assert (mode,n,p,q)==(cli[0],case["n_hex"],case["p_hex"],case["q_hex"])
                assert int(p,16)*int(q,16)==int(n,16) and hit in ("0","1")
                canonical=(p,q,winner,hit)
                if name=="eager":
                    answers[n]=canonical
                else:
                    assert answers[n]==canonical,(n,answers[n],canonical)
                    rows.append(dict(n_hex=n,p_hex=p,q_hex=q,bits=bits,winner=winner,hit=hit))
    assert len(rows)==432 and len(answers)==432
    return rows


def measure(out, library):
    paths=[out/("lazy-"+f+".tsv") for f in ("runs","shards","summary","startup","winners")]
    if any(p.exists() for p in paths):
        raise ValueError("complete follow-up output paths need to be unused")
    study.validate(out/"freeze.json")
    study.validate(out/"seal.json")
    study.validate(out/"batch-freeze.json")
    files=[Path(__file__),HERE/"batch.py",out/"seal.json",out/"batch-freeze.json",
           out/"inputs.tsv",out/"reference.plan",out/"expanded.plan",library,
           Path(study.NATIVE["FACUL_LIB"]),library.with_name("lazy-build.json"),
           library.with_name("lazy-check.json")]
    study.freeze(out/"lazy-freeze.json",dict(hashes={str(p):study.digest(p) for p in files},
           primary="end-to-end eager vs lazy expanded; fresh run on already opened panel",
           workers=CAPS,arms=ARMS,no_input_repeats=4,
           audit="compare p,q,hit,winner exactly on all 432 inputs",
           timing="identical input permutations/sharding and external wall boundaries to batch.py"))
    cases=study.read(out/"inputs.tsv")
    assert len(cases)==432 and len({r["n_hex"] for r in cases})==432
    assert (out/"expanded.plan").read_bytes()==(out/"reference.plan").read_bytes()
    runs,shards,startups=[],[],[]
    with tempfile.TemporaryDirectory() as tmp:
        arms=study.arms(out,Path(tmp))
        for rep in range(4):
            order=list(itertools.product(ARMS,CAPS))
            random.Random(2150279+rep%2).shuffle(order)
            if rep>=2:
                order.reverse()
            widths=list(study.WIDTHS)
            random.Random(204767+rep).shuffle(widths)
            panels={}
            for bits in widths:
                group=[r for r in cases if int(r["bits"])==bits]
                random.Random(624941+bits+37*rep).shuffle(group)
                panels[bits]=group
            for slot,(name,workers) in enumerate(order):
                before=study.cpu_ticks()
                start=time.perf_counter_ns()
                records=[]
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    for bits in widths:
                        args,env=configuration(name,bits,arms,library)
                        jobs=[pool.submit(batch.shard,args,env,panels[bits][i::workers])
                              for i in range(workers)]
                        for i,job in enumerate(jobs):
                            records.append(dict(rep=rep,slot=slot,arm=name,workers=workers,bits=bits,
                                                worker=i,**job.result()))
                assert sum(r["inputs"] for r in records)==432
                wall=time.perf_counter_ns()-start
                runs.append(dict(rep=rep,slot=slot,arm=name,workers=workers,inputs=432,wall_ns=wall,
                     solver_cpu_ns=sum(r["solver_cpu_ns"] for r in records),
                     max_worker_rss_bytes=max(r["rss_bytes"] for r in records),
                     host_busy_percent=study.machine_busy(before,study.cpu_ticks())))
                shards.extend(records)
            print(f"Follow-up batch repetition {rep+1}/4 complete.",flush=True)
        # Complete startup and retirement, alone, after the main timing blocks.
        for rep in range(4):
            order=list(ARMS)
            random.Random(495323+rep%2).shuffle(order)
            if rep>=2:
                order.reverse()
            for slot,name in enumerate(order):
                args,env=configuration(name,112,arms,library)
                start=time.perf_counter_ns()
                lines,peak=study.pairproof.run_block([str(study.ENGINE),*args],"",env)
                ns=time.perf_counter_ns()-start
                assert not lines
                startups.append(dict(rep=rep,slot=slot,arm=name,wall_ns=ns,
                                     rss_bytes=peak if batch.sys.platform=="darwin" else peak*1024))
        witnesses=verify_winners(cases,arms,library)
    assert len(runs)==32 and len(shards)==240
    prior=study.read(out/"batch-shards.tsv")
    expected={(int(r["rep"]),int(r["workers"]),int(r["bits"]),int(r["worker"])):r["verified_sha256"]
              for r in prior}
    for r in shards:
        assert expected[r["rep"],r["workers"],r["bits"],r["worker"]]==r["verified_sha256"]
    study.write(paths[0],runs)
    study.write(paths[1],shards)
    study.write(paths[2],summary(runs))
    study.write(paths[3],startups)
    study.write(paths[4],witnesses)


def summary(runs):
    table={}
    for name,workers in itertools.product(ARMS,CAPS):
        rows=sorted((r for r in runs if (r["arm"],int(r["workers"]))==(name,workers)),
                    key=lambda r:int(r["rep"]))
        assert len(rows)==4
        table[name,workers]=[int(r["wall_ns"]) for r in rows]
    out=[]
    for (name,workers),ts in table.items():
        row=dict(arm=name,workers=workers,inputs=432,repetitions=4,
                 median_wall_ms=f"{statistics.median(ts)/1e6:.3f}",
                 products_per_second=f"{432e9/statistics.median(ts):.3f}")
        for key,ref in (("vs_eager",table["eager",workers]),("vs_retained",table["retained1",workers]),
                        ("scaling",table[name,1])):
            ratios=[t/u for t,u in zip(ref,ts,strict=True)]
            for statistic,fn in (("median",statistics.median),("min",min),("max",max)):
                row[key+"_"+statistic]=f"{fn(ratios):.5f}"
        out.append(row)
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--library",type=Path,default=Path("/private/tmp/order-geometry-lazy/libfaculbench.dylib"))
    parser.add_argument("--summarize",action="store_true")
    args=parser.parse_args()
    out=args.out.resolve()
    if args.summarize:
        study.write(out/"lazy-summary.tsv",summary(study.read(out/"lazy-runs.tsv")))
    else:
        measure(out,args.library.resolve())
