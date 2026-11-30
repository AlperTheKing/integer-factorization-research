"""Cross-check portable Yamaquasi, single-engine PARI and the two-worker solvers."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile

from race_join_study import block, read, write, WIDTHS, SHAPES
from rustlib_build import digest

HERE=Path(__file__).resolve().parent
ARMS=("prior_switch","donate","race","retained2","pari1","yama1","yama2")
FIELDS="panel rep bits shape idx arm n_hex p_hex q_hex wall_ns cpu_ns".split()
INPUT_SHA="8fcdaf0513620ca71c7ad93848e541fa3eec2ed7ffccc30a60981db1b64a4370"


def rotation(rep,wi):
    perm=random.Random(823541+(rep%2)).sample(list(ARMS),len(ARMS))
    perm=perm[wi:]+perm[:wi]
    return perm if rep<2 else list(reversed(perm))


def extra(directory,arm,cases,rep):
    env=dict(os.environ,OMP_NUM_THREADS="1",RAYON_NUM_THREADS="1")
    with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as dst,tempfile.TemporaryFile() as err:
        src.write("".join(r["n_hex"]+"\n" for r in cases).encode())
        src.seek(0)
        proc=subprocess.Popen([directory/"extra",arm],stdin=src,stdout=dst,stderr=err,env=env)
        _,status,usage=os.wait4(proc.pid,0)
        proc.returncode=os.waitstatus_to_exitcode(status)
        err.seek(0)
        stderr=err.read()
        if proc.returncode or stderr:
            raise RuntimeError((proc.returncode,stderr[:500]))
        dst.seek(0)
        rows=[]
        for r,line in zip(cases,dst,strict=True):
            label,n,p,q,ns,cpu=line.decode().split()
            assert label==arm and (n,p,q)==tuple(r[k] for k in ("n_hex","p_hex","q_hex"))
            assert int(ns)>0 and int(cpu)>0
            if r["panel"]!="warm":
                rows.append(dict(r,rep=rep,arm=arm,wall_ns=ns,cpu_ns=cpu))
    return rows,usage.ru_maxrss


def measure(a):
    cases=read(a.out/"race_join-inputs.tsv")
    output=[]
    rss=[]
    for rep in range(4):
        for i,w in enumerate(WIDTHS):
            choose=[r for r in cases if int(r["bits"])==w]
            warm=[r for r in choose if r["panel"]=="warm"]
            sample=[r for r in choose if r["panel"]!="warm"]
            items=warm+random.Random(828327+rep*37+w).sample(sample,len(sample))
            for slot,arm in enumerate(rotation(rep,i)):
                if arm in ("pari1","yama1","yama2"):
                    rows,peak=extra(a.study,arm,items,rep)
                else:
                    rows,peak=block(a,arm,items,rep)
                output.extend({k:r[k] for k in FIELDS} for r in rows)
                rss.append(dict(rep=rep,bits=w,slot=slot,arm=arm,peak_bytes=peak))
    write(a.study/"race_extra-calls.tsv.gz",FIELDS,output)
    write(a.study/"race_extra-rss.tsv",list(rss[0]),rss)


def analyze(a):
    inputs=read(a.out/"race_join-inputs.tsv")
    cases={r["n_hex"]:r for r in inputs if r["panel"]!="warm"}
    assert len(cases)==288
    obs=defaultdict(list)
    for r in read(a.study/"race_extra-calls.tsv.gz"):
        n=r["n_hex"]
        assert all(r[k]==cases[n][k] for k in ("panel","bits","shape","idx","p_hex","q_hex"))
        obs[r["arm"],n].append(r)
    assert len(obs)==len(ARMS)*288 and all(sorted(int(r["rep"]) for r in v)==list(range(4)) for v in obs.values())
    per={(arm,n):[statistics.median(int(x[k]) for x in records) for k in ("wall_ns","cpu_ns")]
         for (arm,n),records in obs.items()}
    rows=[];ratios=[]
    scopes=["all","c","d",*SHAPES,*map(str,WIDTHS)]
    for scope in scopes:
        ns=[n for n,r in cases.items() if scope=="all" or scope in (r["panel"],r["bits"],r["shape"])]
        groups=defaultdict(list)
        for n in ns:
            r=cases[n];groups[r["panel"],r["bits"],r["shape"]].append(n)
        rs=random.Random(823417)
        weights=[[n for g in groups.values() for n in rs.choices(g,k=len(g))] for _ in range(2000)]
        sums={arm:sum(per[arm,n][0] for n in ns) for arm in ARMS}
        boots={arm:[sum(per[arm,n][0] for n in ws) for ws in weights] for arm in ARMS}
        for arm in ARMS:
            rows.append(dict(scope=scope,arm=arm,inputs=len(ns),
                             wall_us=round(sums[arm]/len(ns)/1000,3),
                             process_cpu_us=round(statistics.mean(per[arm,n][1] for n in ns)/1000,3)))
        for candidate in ("prior_switch","donate","yama1","pari1"):
            for ref in (x for x in ARMS if x!=candidate):
                boot=sorted(b/a for a,b in zip(boots[candidate],boots[ref]))
                ratios.append(dict(scope=scope,candidate=candidate,reference=ref,
                                   ref_div_candidate=round(sums[ref]/sums[candidate],5),
                                   lo95=round(boot[49],5),hi95=round(boot[1949],5)))
    write(a.study/"race_extra-summary.tsv",list(rows[0]),rows)
    write(a.study/"race_extra-ratios.tsv",list(ratios[0]),ratios)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","measure","analyze"))
    for name in ("study","out","first","ref","grid"):
        cli.add_argument(name,type=lambda s:Path(s).resolve())
    a=cli.parse_args()
    pin=json.loads((a.out/"race_join-freeze.json").read_text())
    inputs=a.out/"race_join-inputs.tsv"
    assert digest(inputs)==INPUT_SHA
    # Verify the original confirmation's binaries and grid using their current paths.
    hashes=pin["hashes"]
    for p in (a.out/"runner",a.first/"runner",a.ref/"runner",a.grid,a.out/"race_join-inputs.tsv"):
        assert hashes[str(p)]==digest(p)
    sources=[Path(__file__),HERE/"race_join_study.py",HERE/"race_extra.rs",HERE/"race_extra_build.py",a.study/"extra",
             a.study/"race_extra-build.json",a.out/"race_join-freeze.json",inputs]
    frozen=dict(arms=ARMS,repetitions=4,case_order="independent shuffle per width and repetition; four warmups per block",
                rotations=[rotation(r,0) for r in range(4)],source_sha256={p.name:digest(p) for p in sources})
    path=a.study/"race_extra-freeze.json"
    if a.action=="freeze":
        path.write_text(json.dumps(frozen,indent=2)+"\n")
    else:
        assert json.loads(path.read_text())==json.loads(json.dumps(frozen))
        if a.action=="measure":measure(a)
        else:analyze(a)


if __name__=="__main__":
    main()
