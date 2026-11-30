"""Fixed total thread budget, measured as complete-batch wall time on tested moduli."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import random
import subprocess
from time import perf_counter_ns

from hybrid_shape_study import WIDTHS, read, write

SETUPS=[
    ("retained",1,1),("retained",2,1),("retained",1,2),
    ("race",1,2),("donate",1,2),("prior_switch",1,2),
    ("retained",4,1),("retained",2,2),("retained",1,4),
    ("race",2,2),("donate",2,2),("prior_switch",2,2),
]


def job(cmd, text, env, cases):
    proc=subprocess.run(cmd,input=text,capture_output=True,text=True,env=env,check=True)
    assert not proc.stderr
    for out,r in zip(proc.stdout.splitlines(),cases,strict=True):
        assert out.split()[1:4]==[r[k] for k in ("n_hex","p_hex","q_hex")]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("first","confirm","reference","grid","out"):
        ap.add_argument(name,type=Path)
    a=ap.parse_args()
    cases=[r for r in read(a.confirm/"race_join-inputs.tsv") if r["panel"]!="warm"]
    rows=[]
    for rep in range(4):
        for w in WIDTHS:
            base=[r for r in cases if int(r["bits"])==w]
            instances=[]
            for repeat in range(3):
                instances.extend(random.Random(281399+w+53*rep+repeat).sample(base,len(base)))
            assert len(base)==96
            env=dict(os.environ,OMP_NUM_THREADS="1",RAYON_NUM_THREADS="1",
                     TIFA_TUNING_DIR=str(a.grid.parent if w==96 else a.first/"empty"))
            order=random.Random(184867+w+rep).sample(SETUPS,len(SETUPS))
            for slot,(engine,processes,workers) in enumerate(order):
                cmd=[(a.first if engine=="race" else a.confirm)/"runner"]
                mode=engine
                if engine=="retained":
                    cmd=[a.reference/"runner","retained"]
                    mode=str(workers)
                tasks=[]
                for i in range(processes):
                    batch=instances[i::processes]
                    text="".join(f"{mode} {r['n_hex']}\n" for r in batch)
                    tasks.append((cmd,text,env,batch))
                start=perf_counter_ns()
                with ThreadPoolExecutor(max_workers=processes) as pool:
                    submitted=[pool.submit(job,*args) for args in tasks]
                    for future in submitted: future.result()
                wall=perf_counter_ns()-start
                rows.append(dict(rep=rep,bits=w,slot=slot,engine=engine,processes=processes,
                                 request_budget=workers,total_budget=processes*workers,
                                 cases=len(base),outputs=len(instances),wall_ns=wall))
    write(a.out,list(rows[0]),rows)


if __name__=="__main__":
    main()
