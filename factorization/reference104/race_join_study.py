"""Blind confirmation for lending an ECM helper to the same relation matrix."""
import argparse
from collections import defaultdict
import csv
import json
import os
from pathlib import Path
import random
import statistics as st
import subprocess
import tempfile

from hybrid_range_study import Cert
from hybrid_shape_study import INPUT_FIELDS, SHAPES, WIDTHS, draw_candidate_prime, read, write
from race_study import HERE, sha

NEW=("donate","donate_sieve","prior_switch","donor_switch")
INITIAL=("race","serial","sieve2","long2")
REF=("retained1","retained2","retained4","stock2","stock4","msiqs4","flint2")
ARMS=NEW+INITIAL+REF
COUNTERS="rounds submitted completed withdrawn main_fills helper_fills main_rows helper_rows".split()
FIELDS="panel rep bits shape idx arm n_hex p_hex q_hex wall_ns cpu_ns ready_ns winner fallback policy api_threads".split()+COUNTERS
SEEDS=(("c",719863),("d",719893),("warm",719897))


def generate(pari):
    cert=Cert(pari)
    rows=[]
    try:
        for panel,seed in SEEDS:
            for bits in WIDTHS:
                for shape in SHAPES:
                    small=bits//2 if shape=="balanced" else int(shape[1:])
                    for i in range(1 if panel=="warm" else 12):
                        rng=random.Random(f"shape-pair:{seed}:{bits}:{shape}:{i}")
                        while True:
                            p,q=sorted((draw_candidate_prime(small,rng),draw_candidate_prime(bits-small,rng)))
                            n=p*q
                            if p!=q and n.bit_length()==bits: break
                        assert cert.prime(p) and cert.prime(q)
                        rows.append(dict(zip(INPUT_FIELDS,(panel,seed,bits,shape,i,f"{n:x}",f"{p:x}",f"{q:x}"))))
    finally:
        cert.close()
    keys={r["n_hex"] for r in rows}
    assert len(rows)==len(keys)==300
    for path in HERE.parent.glob("**/*inputs*.tsv"):
        if path.name=="race_join-inputs.tsv": continue
        with path.open() as f:
            assert all(r.get("n_hex") not in keys for r in csv.DictReader((l for l in f if not l.startswith("#")),delimiter="\t")),path
    return rows


def freeze(a):
    runner=a.out/"runner"
    if a.action=="freeze":
        a.out.mkdir()
        (a.out/"empty").mkdir()
        cmd=["rustc","--edition=2021","-C","opt-level=3","-C","target-cpu=generic","-C","panic=abort",
             "-C","no-vectorize-loops","-C","no-vectorize-slp",HERE/"race_join_service.rs"]
        for lib in (a.native,a.join):
            cmd+=["-L","native="+str(lib),"-C","link-arg=-Wl,-rpath,"+str(lib)]
        subprocess.run(cmd+["-o",runner],check=True)
        records=generate(a.pari)
        assert not {r["n_hex"] for r in records} & {r["n_hex"] for r in read(a.first/"race-inputs.tsv")}
        write(a.out/"race_join-inputs.tsv",INPUT_FIELDS,records)
    files=[runner,a.first/"runner",a.ref/"runner",*sorted(a.ref.glob("*.dylib")),a.join/"libjoinnative.dylib",
           a.native/"libracenative.dylib",a.grid,a.out/"race_join-inputs.tsv"]
    files += [HERE/n for n in ("race_join.c","race_join_build.py","race_join_service.rs","race_join_protocol.json","race_join_study.py")]
    meta=dict(arms=ARMS,protocol=json.loads((HERE/"race_join_protocol.json").read_text()),
              hashes={str(p):sha(p) for p in files})
    frozen=a.out/"race_join-freeze.json"
    if a.action=="freeze": frozen.write_text(json.dumps(meta,indent=2)+"\n")
    else: assert json.loads(frozen.read_text())==json.loads(json.dumps(meta))


def block(a,arm,cases,rep):
    external=arm in REF
    if external:
        cmd=[a.ref/"runner",arm[:-1]]
        mode=arm[-1]
    else:
        cmd=[(a.out if arm in NEW else a.first)/"runner"]
        mode=arm
    w=int(cases[0]["bits"])
    env=dict(os.environ,OMP_NUM_THREADS="1",RAYON_NUM_THREADS="1",
             TIFA_TUNING_DIR=str(a.grid.parent if w==96 else a.out/"empty"))
    with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as dst,tempfile.TemporaryFile() as err:
        src.write("".join(f"{mode} {r['n_hex']}\n" for r in cases).encode());src.seek(0)
        proc=subprocess.Popen(cmd,stdin=src,stdout=dst,stderr=err,env=env)
        _,status,usage=os.wait4(proc.pid,0)
        proc.returncode=os.waitstatus_to_exitcode(status)
        err.seek(0)
        stderr=err.read().decode()
        if proc.returncode or stderr: raise RuntimeError((cmd,arm,proc.returncode,stderr[:1000]))
        dst.seek(0)
        result=[]
        for row,line in zip(cases,dst,strict=True):
            fields=line.decode().split()
            label,n,p,q,ns,cpu=fields[:6]
            assert label==mode and (n,p,q)==tuple(row[k] for k in ("n_hex","p_hex","q_hex"))
            ready=winner=""
            policy=arm
            counts=[""]*len(COUNTERS)
            if external:
                fallback,workers=fields[6:]
            elif arm in NEW:
                ready,winner,fallback,policy,*counts=fields[6:]
                assert len(counts)==8 and int(counts[1])==int(counts[2])+int(counts[3])
                workers=2
            else:
                ready,winner,fallback=fields[6:]
                workers=1 if arm=="serial" else 2
            if ready: assert 0<=int(ready)<=int(ns)
            if row["panel"]!="warm":
                values=(row["panel"],rep,w,row["shape"],row["idx"],arm,n,p,q,ns,cpu,ready,winner,fallback,policy,workers,*counts)
                result.append(dict(zip(FIELDS,values,strict=True)))
        return result,usage.ru_maxrss


def measure(a):
    cases=read(a.out/"race_join-inputs.tsv")
    output=[]
    rss=[]
    for rep in range(4):
        arms=random.Random(719921+rep).sample(list(ARMS),len(ARMS))
        for w in WIDTHS:
            selected=[r for r in cases if int(r["bits"])==w and r["panel"]!="warm"]
            warm=[r for r in cases if int(r["bits"])==w and r["panel"]=="warm"]
            items=warm+random.Random(w+rep*493).sample(selected,len(selected))
            for j,arm in enumerate(arms):
                data,peak=block(a,arm,items,rep)
                output.extend(data);rss.append(dict(rep=rep,bits=w,slot=j,arm=arm,peak_bytes=peak))
    write(a.out/"race_join-calls.tsv.gz",FIELDS,output)
    write(a.out/"race_join-rss.tsv",list(rss[0]),rss)


def analyze(a):
    records=read(a.out/"race_join-calls.tsv.gz")
    cases={}
    groups=defaultdict(list)
    for r in records:
        groups[r["arm"],r["n_hex"]].append(r)
        cases[r["n_hex"]]=(r["panel"],r["bits"],r["shape"])
    assert len(groups)==288*len(ARMS) and all(len(v)==4 for v in groups.values())
    wall={k:st.median(int(r["wall_ns"]) for r in v) for k,v in groups.items()}
    cpu={k:st.median(int(r["cpu_ns"]) for r in v) for k,v in groups.items()}
    table=[];ratios=[]
    for cut in ("all","c","d",*SHAPES,*map(str,WIDTHS)):
        ns=[n for n,key in cases.items() if cut=="all" or cut in key]
        strata=defaultdict(list)
        for n in ns: strata[cases[n]].append(n)
        for arm in ARMS:
            values=[r for n in ns for r in groups[arm,n]]
            table.append(dict(scope=cut,arm=arm,inputs=len(ns),wall_us=round(st.mean(wall[arm,n] for n in ns)/1000,3),
                              cpu_us=round(st.mean(cpu[arm,n] for n in ns)/1000,3),
                              ec_wins=sum(r["winner"]=="2" for r in values),
                              helped_calls=sum(int(r["helper_fills"] or 0)>0 for r in values),
                              helper_rows=sum(int(r["helper_rows"] or 0) for r in values),calls=len(values),
                              fallbacks=sum(int(r["fallback"]) for r in values)))
        rng=random.Random(733141)
        sample=[[n for g in strata.values() for n in rng.choices(g,k=len(g))] for _ in range(2000)]
        boots={arm:[sum(wall[arm,n] for n in ss) for ss in sample] for arm in ARMS}
        sums={arm:sum(wall[arm,n] for n in ns) for arm in ARMS}
        for arm in ("donate","prior_switch","donor_switch"):
            for ref in (x for x in ARMS if x!=arm):
                ci=sorted(x/y for x,y in zip(boots[ref],boots[arm]))
                ratios.append(dict(scope=cut,candidate=arm,reference=ref,ratio=round(sums[ref]/sums[arm],5),
                                   lo95=round(ci[49],5),hi95=round(ci[1949],5)))
    write(a.out/"race_join-summary.tsv",list(table[0]),table)
    write(a.out/"race_join-ratios.tsv",list(ratios[0]),ratios)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","measure","analyze"))
    for name in ("native","join","first","ref","grid","pari","out"):
        parser.add_argument(name,type=lambda x:Path(x).resolve())
    args=parser.parse_args()
    if args.action=="analyze": analyze(args)
    else:
        freeze(args)
        if args.action=="measure": measure(args)
