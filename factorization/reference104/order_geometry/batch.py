"""Measure complete 432-input throughput of one and four scalar processes."""
import argparse
import hashlib
import importlib.util
import itertools
import random
import statistics
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("order_geometry_study", HERE/"study.py")
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)
METHODS = ("expanded","reference","smallauto","retained1")
CAPS = (1,4)


def shard(args, environment, cases):
    body = "".join(case["n_hex"]+"\n" for case in cases)
    lines, rss = study.pairproof.run_block([str(study.ENGINE),*args],body,environment)
    transcript = hashlib.sha256()
    cpu_ns = 0
    for row, line in zip(cases,lines,strict=True):
        mode,n,p,q,wall,cpu,winner,hit = line.split()
        assert mode == args[0] and (n,p,q) == (row["n_hex"],row["p_hex"],row["q_hex"])
        assert int(p,16)*int(q,16)==int(n,16)
        assert hit in ("0","1") and winner and int(wall)>0 and int(cpu)>=0
        transcript.update(f"{n} {p} {q}\n".encode())
        cpu_ns += int(cpu)
    return dict(inputs=len(cases),rss_bytes=rss if sys.platform=="darwin" else rss*1024,
                solver_cpu_ns=cpu_ns, verified_sha256=transcript.hexdigest())


def summarize(runs):
    by_config = {(m,w):[r for r in runs if r["arm"]==m and int(r["workers"])==w]
                 for m,w in itertools.product(METHODS,CAPS)}
    def elapsed(m,w):
        return [int(r["wall_ns"]) for r in sorted(by_config[m,w],key=lambda r:int(r["rep"]))]
    out = []
    for m,w in by_config:
        totals=elapsed(m,w)
        assert len(totals)==4 and all(int(r["inputs"])==432 for r in by_config[m,w])
        direct=elapsed("retained1",w)
        one=elapsed(m,1)
        sec=statistics.median(totals)/1e9
        ratios=[t/u for t,u in zip(direct,totals,strict=True)]
        scale=[t/u for t,u in zip(one,totals,strict=True)]
        out.append(dict(arm=m,workers=w,batches=4,inputs_per_batch=432,
                        median_wall_ms=f"{sec*1000:.3f}",
                        products_per_second=f"{432/sec:.3f}",
                        paired_vs_retained_median=f"{statistics.median(ratios):.5f}",
                        paired_vs_retained_min=f"{min(ratios):.5f}",
                        paired_vs_retained_max=f"{max(ratios):.5f}",
                        paired_scaling_median=f"{statistics.median(scale):.5f}",
                        paired_scaling_min=f"{min(scale):.5f}",
                        paired_scaling_max=f"{max(scale):.5f}"))
    return out


def run(out):
    paths=[out/"batch-runs.tsv",out/"batch-shards.tsv",out/"batch-summary.tsv"]
    if any(p.exists() for p in paths):
        raise ValueError("batch outputs already exist")
    study.validate(out/"freeze.json")
    study.validate(out/"seal.json")
    cases=study.read(out/"inputs.tsv")
    if len(cases)!=432 or len({r["n_hex"] for r in cases})!=432:
        raise ValueError("expected 432 distinct blind inputs")
    if any(study.EMPTY.iterdir()):
        raise ValueError("empty tuning directory is not empty")
    freeze_paths=[Path(__file__),out/"inputs.tsv",out/"freeze.json",out/"seal.json",
                  out/"expanded.plan",out/"reference.plan",HERE/"protocol.md"]
    study.freeze(out/"batch-freeze.json", dict(hashes={str(p):study.digest(p) for p in freeze_paths},
                 arms=METHODS,workers=CAPS,repetitions=4,inputs_per_batch=432,
                 timing="input distribution, temporary file I/O, startup, per-width retirement, labels and product checks"))
    runs,shards=[],[]
    with tempfile.TemporaryDirectory() as tmp:
        methods=study.arms(out,Path(tmp))
        for rep in range(4):
            order=list(itertools.product(METHODS,CAPS))
            random.Random(2100611+rep%2).shuffle(order)
            if rep>=2:
                order.reverse()
            widths=list(study.WIDTHS)
            random.Random(204767+rep).shuffle(widths)
            # Choose a common permutation before the clock. Build and encode every
            # worker's actual input, including its shard assignment, inside the clock.
            panels={}
            for bits in widths:
                rows=[r for r in cases if int(r["bits"])==bits]
                assert len(rows)==144
                random.Random(624941+bits+37*rep).shuffle(rows)
                panels[bits]=rows
            for slot,(method,workers) in enumerate(order):
                before=study.cpu_ticks()
                start=time.perf_counter_ns()
                records=[]
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    for bits in widths:
                        env=study.environment(bits)
                        jobs=[pool.submit(shard,methods[method],env,panels[bits][i::workers])
                              for i in range(workers)]
                        for i,job in enumerate(jobs):
                            result=job.result()
                            records.append(dict(rep=rep,slot=slot,arm=method,workers=workers,
                                                bits=bits,worker=i,**result))
                assert sum(r["inputs"] for r in records)==432
                wall=time.perf_counter_ns()-start
                runs.append(dict(rep=rep,slot=slot,arm=method,workers=workers,inputs=432,
                                 wall_ns=wall,solver_cpu_ns=sum(r["solver_cpu_ns"] for r in records),
                                 max_worker_rss_bytes=max(r["rss_bytes"] for r in records),
                                 host_busy_percent=study.machine_busy(before,study.cpu_ticks())))
                shards.extend(records)
            print(f"Throughput repetition {rep+1}/4 complete.",flush=True)
    assert len(runs)==32 and len(shards)==240
    # Every arm must have delivered exactly the same validated pairs per shard.
    for rep,bits,workers in itertools.product(range(4),study.WIDTHS,CAPS):
        for i in range(workers):
            selected=[r for r in shards if (r["rep"],r["bits"],r["workers"],r["worker"])==(rep,bits,workers,i)]
            assert len(selected)==len(METHODS) and len({r["verified_sha256"] for r in selected})==1
    study.write(paths[0],runs)
    study.write(paths[1],shards)
    study.write(paths[2],summarize(runs))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path)
    cli.add_argument("--summarize",action="store_true",help="recompute the summary from archived batch times")
    args=cli.parse_args()
    directory=args.out.resolve()
    if args.summarize:
        study.write(directory/"batch-summary.tsv",summarize(study.read(directory/"batch-runs.tsv")))
    else:
        run(directory)
