"""Fresh paired one-modulus experiment on two scalar workers."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import random
import statistics
import tempfile

import study as base
from study_analyze import percentile

HERE = Path(__file__).resolve().parent
SEEDS = {"r":954701, "s":954713, "t":954733}
EDWARDS = Path(os.environ.get("EDWARDS_RUNNER","/private/tmp/order-geometry-race/runner"))
METHODS = {
    "edwards_race":("new","race"), "edwards_switch":("new","switch"),
    "previous_race":("old","race"), "previous_switch":("old","switch"),
    "retained2":("old","retained2"), "stock2":("old","stock2"),
    "retained1":("old","retained1"), "scalar_edwards":("old","sequence-general"),
}


def panel(out):
    if (out/"inputs.tsv").exists():
        raise ValueError("panel already exists")
    seen={r["n_hex"] for file in (base.TRAIN,base.PREV/"study-inputs.tsv",base.PREV/"follow-inputs.tsv",
                                   HERE/"data/inputs.tsv") for r in base.read(file)}
    assert len(seen)==396+192+192+432
    cert=base.Cert(base.PARI)
    rows=[]
    try:
        for panel_id, seed in SEEDS.items():
            for bits in base.WIDTHS:
                for shape in base.SHAPES:
                    small=bits//2 if shape=="balanced" else int(shape[1:])
                    for idx in range(12):
                        rng=random.Random(f"two-worker-edwards-1:{seed}:{bits}:{shape}:{idx}")
                        while True:
                            p,q=sorted((base.draw_candidate_prime(small,rng),base.draw_candidate_prime(bits-small,rng)))
                            n=p*q
                            if n.bit_length()==bits and p!=q and format(n,"x") not in seen:
                                break
                        assert cert.prime(p) and cert.prime(q)
                        seen.add(format(n,"x"))
                        rows.append(dict(zip(base.INPUT_FIELDS,(panel_id,seed,bits,shape,idx,
                                             format(n,"x"),format(p,"x"),format(q,"x")))))
    finally:
        cert.close()
    assert len(rows)==432
    base.write(out/"inputs.tsv",rows)
    base.freeze(out/"panel.json",dict(seeds=SEEDS,sha256=base.digest(out/"inputs.tsv"),
                  protocol_sha256=base.digest(HERE/"race-protocol.md")))


def lock(out):
    meta=json.loads((out/"panel.json").read_text())
    base.check_file(out/"inputs.tsv",meta["sha256"])
    base.check_file(HERE/"race-protocol.md",meta["protocol_sha256"])
    files=[EDWARDS, base.ENGINE, base.NATIVE["YAFU_PROBE_LIB"], base.NATIVE["A4PAIR_LIB"],
           base.GRID,base.TRAIN,out/"inputs.tsv",out/"panel.json",HERE/"race-protocol.md",Path(__file__),
           *sorted(base.NATIVE["PAIRPROOF_REFERENCES"].glob("*.dylib")),
           Path("/private/tmp/shape-race-build-01/libracenative.dylib")]
    # Include the worker's own library, which is resolved by the runner at load time.
    files.extend(sorted(EDWARDS.parent.glob("*.dylib")))
    files.extend(sorted(EDWARDS.parent.glob("*build.json")))
    base.freeze(out/"freeze.json",dict(hashes={str(p):base.digest(p) for p in files},
                modes=METHODS,os=list(os.uname()),worker_caps="2 except retained1, scalar_edwards"))


def measure(out):
    base.validate(out/"freeze.json")
    if (out/"calls.tsv.gz").exists():
        raise ValueError("timings already exist")
    cases=base.read(out/"inputs.tsv")
    warm=[r for r in base.read(base.TRAIN) if r["panel"]=="warm"]
    rows,blocks=[],[]
    with tempfile.TemporaryDirectory() as tmp:
        edwards_plan=base.fixed_plans(Path(tmp))["smalledw"][1]
        for rep in range(4):
            for bits in base.WIDTHS:
                active=[r for r in cases if int(r["bits"])==bits]
                random.Random(1758123+11*rep+bits).shuffle(active)
                items=[r for r in warm if int(r["bits"])==bits]+active
                order=list(METHODS)
                random.Random(1467049+bits+113*(rep%2)).shuffle(order)
                if rep>=2:
                    order.reverse()
                body="".join(r["n_hex"]+"\n" for r in items)
                for slot,name in enumerate(order):
                    binary,mode=METHODS[name]
                    cmd=[str(EDWARDS if binary=="new" else base.ENGINE),mode]
                    if name=="scalar_edwards":
                        cmd.append(edwards_plan)
                    before=base.cpu_ticks()
                    lines,rss=base.pairproof.run_block(cmd,body,base.environment(bits))
                    busy=base.machine_busy(before,base.cpu_ticks())
                    for r,line in zip(items,lines,strict=True):
                        got,n,p,q,ns,cpu,winner,hit=line.split()
                        assert (got,n,p,q)==(mode,r["n_hex"],r["p_hex"],r["q_hex"])
                        assert int(p,16)*int(q,16)==int(n,16) and int(ns)>0 and int(cpu)>=0
                        if r["panel"]!="warm":
                            rows.append(dict(panel=r["panel"],bits=bits,shape=r["shape"],n_hex=n,p_hex=p,q_hex=q,
                                  rep=rep,slot=slot,method=name,wall_ns=int(ns),cpu_ns=int(cpu),winner=winner,hit=int(hit)))
                    blocks.append(dict(rep=rep,bits=bits,slot=slot,method=name,rss_bytes=rss,host_busy=busy))
            print("race repetition",rep+1,"complete",flush=True)
    assert len(rows)==432*4*len(METHODS)
    base.write(out/"calls.tsv.gz",rows)
    base.write(out/"blocks.tsv",blocks)


def analyze(out):
    labels={r["n_hex"]:r for r in base.read(out/"inputs.tsv")}
    measured=defaultdict(list)
    for r in base.read(out/"calls.tsv.gz"):
        n=r["n_hex"]
        assert (r["p_hex"],r["q_hex"])==(labels[n]["p_hex"],labels[n]["q_hex"])
        measured[r["method"],n].append(r)
    costs={}
    for key,rows in measured.items():
        assert sorted(int(r["rep"]) for r in rows)==list(range(4))
        costs[key]=tuple(statistics.median(int(r[f]) for r in rows) for f in ("wall_ns","cpu_ns"))
    groups={"all":sorted(labels)}
    for field in ("panel","bits","shape"):
        for v in sorted({r[field] for r in labels.values()}):
            groups[v]=[n for n in groups["all"] if labels[n][field]==v]
    summary,ratios=[],[]
    contrasts=[("edwards_race",b) for b in METHODS if b!="edwards_race"]
    contrasts += [("edwards_switch","previous_switch"),("edwards_switch","retained2")]
    for group,nums in groups.items():
        elapsed={m:[costs[m,n][0] for n in nums] for m in METHODS}
        for m,a in elapsed.items():
            summary.append(dict(group=group,method=m,inputs=len(nums),
                   mean_wall_us=f"{statistics.mean(a)/1000:.3f}",
                   mean_cpu_us=f"{statistics.mean(costs[m,n][1] for n in nums)/1000:.3f}",
                   prefix_wins=sum(int(r["hit"]) for n in nums for r in measured[m,n])))
        strata=defaultdict(list)
        for i,n in enumerate(nums):
            r=labels[n]
            strata[r["panel"],r["bits"],r["shape"]].append(i)
        rng=random.Random("two-worker-edwards-ci/"+group)
        bs=defaultdict(list)
        for _ in range(2000):
            ix=[i for ids in strata.values() for i in rng.choices(ids,k=len(ids))]
            totals={m:sum(a[i] for i in ix) for m,a in elapsed.items()}
            for a,b in contrasts:
                bs[a,b].append(totals[b]/totals[a])
        for (a,b),draws in bs.items():
            draws.sort()
            ratios.append(dict(group=group,candidate=a,reference=b,
                       ratio=f"{sum(elapsed[b])/sum(elapsed[a]):.5f}",
                       lo95=f"{percentile(draws,.025):.5f}",hi95=f"{percentile(draws,.975):.5f}"))
    base.write(out/"summary.tsv",summary)
    base.write(out/"ratios.tsv",ratios)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["panel","lock","measure","analyze"])
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    dest=args.out.resolve()
    dest.mkdir(parents=True,exist_ok=True)
    {"panel":panel,"lock":lock,"measure":measure,"analyze":analyze}[args.phase](dest)
