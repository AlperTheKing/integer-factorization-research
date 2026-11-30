"""Freeze inputs and compare resident scalar and parallel solvers on the same moduli."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path
import random
import statistics as st
import subprocess
import tempfile

from hybrid_shape_study import WIDTHS, SHAPES, INPUT_FIELDS, draw_candidate_prime, read, write
from hybrid_range_study import Cert

HERE = Path(__file__).resolve().parent
OWN = ("general","long","sieve","serial","race","sieve2","long2")
ARMS = (*OWN,"stock1","stock2","stock4","retained1","retained2","retained4","msiqs1","msiqs4","flint2")
SEEDS = {"a":719821,"b":719839,"warm":719851}
FIELDS = "panel rep bits shape idx n_hex arm wall_ns cpu_ns ready_ns winner fallback api_threads".split()


def generate(pari):
    cert = Cert(pari)
    rows = []
    try:
        for panel,seed in SEEDS.items():
            for bits in WIDTHS:
                for shape in SHAPES:
                    small = bits//2 if shape=="balanced" else int(shape[1:])
                    for i in range(1 if panel=="warm" else 8):
                        rng = random.Random(f"shape-pair:{seed}:{bits}:{shape}:{i}")
                        while True:
                            p,q = sorted((draw_candidate_prime(small,rng),draw_candidate_prime(bits-small,rng)))
                            n = p*q
                            if n.bit_length()==bits and p!=q:
                                break
                        assert cert.prime(p) and cert.prime(q)
                        rows.append(dict(zip(INPUT_FIELDS,(panel,seed,bits,shape,i,f"{n:x}",f"{p:x}",f"{q:x}"))))
    finally:
        cert.close()
    numbers = {r["n_hex"] for r in rows}
    assert len(numbers)==len(rows)==204
    for path in HERE.parent.glob("**/*inputs*.tsv"):
        if path.name=="race-inputs.tsv": continue
        with path.open() as f:
            assert all(r.get("n_hex") not in numbers for r in csv.DictReader((s for s in f if not s.startswith("#")),delimiter="\t")),path
    return rows


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def flight(args):
    out = args.out
    runner = out/"runner"
    build = ["rustc","--edition=2021","-C","opt-level=3","-C","panic=abort","-C","target-cpu=generic",
             "-C","no-vectorize-loops","-C","no-vectorize-slp",str(HERE/"race_service.rs"),
             "-L","native="+str(args.native),"-C","link-arg=-Wl,-rpath,"+str(args.native),"-o",str(runner)]
    if args.action=="freeze":
        out.mkdir()
        (out/"empty").mkdir()
        subprocess.run(build,check=True)
        rows=generate(args.pari)
        write(out/"race-inputs.tsv",INPUT_FIELDS,rows)
    files = [runner,args.native/"libracenative.dylib",args.ref/"runner",args.grid,out/"race-inputs.tsv"]
    files += sorted(args.ref.glob("*.dylib"))
    files += [HERE/n for n in ("race_native.c","race_build.py","parallel_ref.c","parallel_ref.py","race_service.rs","race_protocol.json","race_study.py")]
    meta = dict(protocol=json.loads((HERE/"race_protocol.json").read_text()),arms=ARMS,
                hashes={str(p.relative_to(HERE)) if p.is_relative_to(HERE) else str(p):sha(p) for p in files})
    key=out/"race-freeze.json"
    if args.action=="freeze":
        key.write_text(json.dumps(meta,indent=2)+"\n")
    else:
        assert json.loads(key.read_text())==json.loads(json.dumps(meta))
    return runner


def dispatch(args,arm,items,rep):
    native=arm in OWN
    env = dict(os.environ,OMP_NUM_THREADS="1",RAYON_NUM_THREADS="1")
    bits=int(items[-1]["bits"])
    env["TIFA_TUNING_DIR"]=str(args.grid.parent if bits==96 else args.out/"empty")
    cmd = [args.out/"runner"] if native else [args.ref/"runner",arm[:-1]]
    token=arm if native else arm[-1]
    with tempfile.TemporaryFile() as source, tempfile.TemporaryFile() as target, tempfile.TemporaryFile() as error:
        source.write("".join(f"{token} {r['n_hex']}\n" for r in items).encode());source.seek(0)
        proc=subprocess.Popen(cmd,stdin=source,stdout=target,stderr=error,env=env)
        _,status,usage=os.wait4(proc.pid,0)
        proc.returncode=os.waitstatus_to_exitcode(status)
        error.seek(0)
        message=error.read().decode()
        if proc.returncode or message:
            raise RuntimeError((cmd,proc.returncode,message[:4000]))
        target.seek(0)
        data=[]
        for row,line in zip(items,target,strict=True):
            if native:
                mode,n,p,q,wall,cpu,ready,winner,fallback=line.decode().split()
                assert mode==arm and int(ready)<=int(wall)
                workers=2 if mode in ("race","sieve2","long2") else 1
            else:
                mode,n,p,q,wall,cpu,fallback,workers=line.decode().split()
                assert mode==token
                ready=winner=""
            assert (n,p,q)==tuple(row[k] for k in ("n_hex","p_hex","q_hex")), (row,arm,n,p,q)
            assert int(wall)>0 and int(cpu)>=0
            if row["panel"]!="warm":
                data.append(dict(zip(FIELDS,(row["panel"],rep,bits,row["shape"],row["idx"],n,arm,wall,cpu,ready,winner,fallback,workers))))
    return data,usage.ru_maxrss


def measure(args):
    cases = read(args.out/"race-inputs.tsv")
    output=[]
    memory=[]
    for rep in range(4):
        permutation=random.Random(172133+rep).sample(list(ARMS),len(ARMS))
        for width in WIDTHS:
            batch=[r for r in cases if int(r["bits"])==width and r["panel"]!="warm"]
            warm=[r for r in cases if int(r["bits"])==width and r["panel"]=="warm"]
            items=warm+random.Random(width+rep*571).sample(batch,len(batch))
            for index,arm in enumerate(permutation):
                data,peak=dispatch(args,arm,items,rep)
                output.extend(data)
                memory.append(dict(rep=rep,bits=width,block=index,arm=arm,peak_bytes=peak))
    write(args.out/"race-calls.tsv.gz",FIELDS,output)
    write(args.out/"race-rss.tsv",list(memory[0]),memory)


def analyze(args):
    data=read(args.out/"race-calls.tsv.gz")
    grouped=defaultdict(list)
    labels={}
    for r in data:
        grouped[r["arm"],r["n_hex"]].append(r)
        labels[r["n_hex"]]=(r["panel"],r["bits"],r["shape"])
    assert len(grouped)==192*len(ARMS) and all(len(v)==4 for v in grouped.values())
    wall={k:st.median(int(r["wall_ns"]) for r in v) for k,v in grouped.items()}
    cpu={k:st.median(int(r["cpu_ns"]) for r in v) for k,v in grouped.items()}
    cuts={"all":list(labels)}
    for key in [*SEEDS.keys(),*SHAPES,*map(str,WIDTHS)]:
        if key!="warm":
            cuts[key]=[n for n,v in labels.items() if key in v]
    table=[]
    for cut,ns in cuts.items():
        for arm in ARMS:
            rows=[r for n in ns for r in grouped[arm,n]]
            table.append(dict(scope=cut,arm=arm,inputs=len(ns),
                              wall_us=round(st.mean(wall[arm,n] for n in ns)/1000,3),
                              cpu_us=round(st.mean(cpu[arm,n] for n in ns)/1000,3),
                              curve_decisions=sum(r["winner"]=="2" for r in rows),
                              completed_calls=len(rows),fallbacks=sum(int(r["fallback"]) for r in rows)))
    write(args.out/"race-summary.tsv",list(table[0]),table)
    relative=[]
    for cut,ns in cuts.items():
        strata=defaultdict(list)
        for n in ns: strata[labels[n]].append(n)
        rng=random.Random(521819)
        samples=[[n for g in strata.values() for n in rng.choices(g,k=len(g))] for _ in range(2000)]
        candidate=sum(wall["race",n] for n in ns)
        den=[sum(wall["race",n] for n in sample) for sample in samples]
        for arm in (a for a in ARMS if a!="race"):
            ratios=sorted(sum(wall[arm,n] for n in sample)/d for sample,d in zip(samples,den))
            relative.append(dict(scope=cut,reference=arm,ratio=round(sum(wall[arm,n] for n in ns)/candidate,5),
                                 lo95=round(ratios[49],5),hi95=round(ratios[1949],5)))
    write(args.out/"race-ratios.tsv",list(relative[0]),relative)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=["freeze","measure","analyze"])
    for name in ("native","ref","grid","pari","out"):
        ap.add_argument(name,type=lambda x:Path(x).resolve())
    args=ap.parse_args()
    if args.action=="analyze":
        analyze(args)
    else:
        flight(args)
        if args.action=="measure": measure(args)
