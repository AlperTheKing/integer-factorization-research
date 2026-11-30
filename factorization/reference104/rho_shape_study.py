"""Fit a bounded scalar rho prefix on the existing training set and test it prospectively."""
import argparse
from collections import defaultdict
import ctypes
import gzip
import json
import os
from pathlib import Path
import random
import statistics
import subprocess

import hybrid_shape_study as shape
from rho_shape_build import ARMS, HERE, RHO, digest

CHOICES=("combined", *RHO)
TRAIN=(*CHOICES,"curve","prior")
CONFIRM=(*CHOICES,"prior","selected","ecm_policy")
FIELDS="panel rep slot bits shape idx n_hex arm chosen fallback wall_ns prefix_hit".split()


def new_panel(libpari, dest):
    lib=ctypes.CDLL(str(libpari))
    lib.pari_init.argtypes=[ctypes.c_size_t,ctypes.c_ulong]
    lib.strtoi.argtypes=[ctypes.c_char_p]
    lib.strtoi.restype=ctypes.c_void_p
    lib.isprime.argtypes=[ctypes.c_void_p]
    lib.isprime.restype=ctypes.c_long
    lib.pari_init(16<<20,500000)
    rows=[]
    seen=set()
    for w in shape.WIDTHS:
        for form in shape.SHAPES:
            size=w//2 if form=="balanced" else int(form[1:])
            for idx in range(8):
                rng=random.Random(f"shape-pair:671379:{w}:{form}:{idx}")
                while True:
                    p,q=sorted([shape.draw_candidate_prime(size,rng),shape.draw_candidate_prime(w-size,rng)])
                    n=p*q
                    if n.bit_length()==w and p!=q and n not in seen: break
                assert all(lib.isprime(lib.strtoi(str(x).encode())) for x in (p,q))
                seen.add(n)
                rows.append(dict(zip(shape.INPUT_FIELDS,("confirm_c",671379,w,form,idx,f"{n:x}",f"{p:x}",f"{q:x}"))))
    lib.pari_close()
    for path in HERE.parent.glob("**/*inputs*.tsv"):
        if path.name=="rho_shape-c-inputs.tsv": continue
        with path.open() as f:
            import csv
            for r in csv.DictReader((s for s in f if not s.startswith("#")),delimiter="\t"):
                if r.get("n_hex"): assert int(r["n_hex"],16) not in seen,path
    shape.write(dest,shape.INPUT_FIELDS,rows)


def measure(a, panel, names):
    old=shape.read(HERE/"hybrid_shape-inputs.tsv")
    shared=shape.read(HERE/"shape_budget-inputs.tsv")
    cases=[r for r in old+shared+shape.read(a.out/"rho_shape-c-inputs.tsv") if r["panel"]==panel]
    warm=[r for r in (old if panel=="train" else shared) if r["panel"]=="warm"]
    assert len(cases)==96 and len(warm)==3
    records=[]
    expected_policy={}
    for rep in range(len(names)):
        seq=names[rep:]+names[:rep]
        for w in shape.WIDTHS:
            batch=[r for r in cases if int(r["bits"])==w]
            random.Random(671531+199*rep+w).shuffle(batch)
            warm_item,=[r for r in warm if int(r["bits"])==w]
            items=[warm_item,*batch]
            data="".join(r["n_hex"]+"\n" for r in items)
            for slot,arm in enumerate(seq):
                build=a.ecm_build if arm=="ecm_policy" else a.build
                cfg={"ecm_policy":a.ecm_cfg,"prior":HERE/"hybrid_shape-policy.cfg",
                     "selected":a.out/"rho_shape-policy.cfg"}.get(arm,build/"direct.cfg")
                hybrid=arm in ("ecm_policy","prior","selected")
                if hybrid:
                    possible=(*ARMS,*RHO) if arm!="ecm_policy" else ("stock","combined","budget30","budget45","budget67","unbalanced","curve")
                    expected_policy[w,arm]=[possible[int(i)] for cut,i in (s.split() for s in cfg.read_text().splitlines()) if int(cut)<=w][-1]
                env=dict(os.environ,OMP_NUM_THREADS="1",RAYON_NUM_THREADS="1",
                         TIFA_TUNING_DIR=str(a.grid.parent if w==96 else build/"empty"))
                proc=subprocess.run([build/"runner",build,"hybrid" if hybrid else arm,cfg],input=data,
                                    env=env,text=True,capture_output=True,check=True,timeout=90)
                for j,(line,expected) in enumerate(zip(proc.stdout.splitlines(),items,strict=True)):
                    hn,chosen,p,q,fb,ns,hit=line.split("\t")
                    assert (hn,p,q)==tuple(expected[k] for k in ("n_hex","p_hex","q_hex"))
                    assert chosen==expected_policy.get((w,arm),arm) and int(ns)>0 and fb=="0"
                    assert hit=="0" or chosen in (*RHO,"curve")
                    if j:
                        row=(panel,rep,slot,w,expected["shape"],expected["idx"],hn,arm,chosen,fb,ns,hit)
                        records.append(dict(zip(FIELDS,row)))
    assert len(records)==96*len(names)**2
    shape.write(a.out/f"rho_shape-{panel}-cases.tsv.gz",FIELDS,records)


def medians(rows):
    groups=defaultdict(list)
    hits={}
    for r in rows:
        k=(r["arm"],int(r["bits"]),r["shape"],r["n_hex"])
        groups[k].append(int(r["wall_ns"]))
        hits.setdefault(k,int(r["prefix_hit"]))
        assert hits[k]==int(r["prefix_hit"])
    return {k:statistics.median(v)/1000 for k,v in groups.items()},hits


def fit(a):
    times,_=medians(shape.read(a.out/"rho_shape-train-cases.tsv.gz"))
    lines=[]
    means=[]
    for w in shape.WIDTHS:
        costs={name:statistics.mean(tuple(t for (arm,b,_,_),t in times.items() if arm==name and b==w))
               for name in CHOICES}
        winner=min(CHOICES,key=costs.get)
        lines.append(f"{0 if w==96 else w} {(*ARMS,*RHO).index(winner)}\n")
        for name,t in costs.items():
            means.append(dict(bits=w,arm=name,mean_us=f"{t:.3f}",chosen=int(name==winner)))
    (a.out/"rho_shape-policy.cfg").write_text("".join(lines))
    shape.write(a.out/"rho_shape-training.tsv",list(means[0]),means)


def summarize(a):
    pool=[]
    for panel in ("confirm_b","confirm_c"):
        rows=shape.read(a.out/f"rho_shape-{panel}-cases.tsv.gz")
        med,hit=medians(rows)
        for w in (*shape.WIDTHS,0):
            for form in ("mix",*shape.SHAPES):
                for arm in CONFIRM:
                    chosen=[k for k in med if k[0]==arm and (not w or k[1]==w) and (form=="mix" or k[2]==form)]
                    assert chosen
                    means={c:statistics.mean(med[(c,*k[1:])] for k in chosen) for c in ("combined","prior","ecm_policy",arm)}
                    rec=dict(panel=panel,bits=w or "mix",shape=form,arm=arm,inputs=len(chosen),mean_us=f"{means[arm]:.3f}",
                             hits=sum(hit[k] for k in chosen))
                    for c in ("combined","prior","ecm_policy"):
                        rec[c+"_div_arm"]=f"{means[c]/means[arm]:.5f}"
                    if arm=="selected":
                        bands=defaultdict(list)
                        for k in chosen: bands[k[1:3]].append(k)
                        rng=random.Random(671443)
                        boots={c:[] for c in ("combined","prior","ecm_policy")}
                        for _ in range(1999):
                            draw=[rng.choice(band) for band in bands.values() for _ in band]
                            den=sum(med[k] for k in draw)
                            for c in boots:
                                boots[c].append(sum(med[(c,*k[1:])] for k in draw)/den)
                        for c,samples in boots.items():
                            samples.sort()
                            rec[c+"_lo95"],rec[c+"_hi95"]=f"{samples[49]:.5f}",f"{samples[1948]:.5f}"
                    pool.append(rec)
    columns=list(dict.fromkeys(k for row in pool for k in row))
    shape.write(a.out/"rho_shape-summary.tsv",columns,pool)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("op",choices=("freeze","train","fit","seal","confirm","summary"))
    for k in ("build","grid","libpari","out"):p.add_argument(k,type=lambda s:Path(s).resolve())
    p.add_argument("--ecm-build",type=lambda s:Path(s).resolve())
    p.add_argument("--ecm-cfg",type=lambda s:Path(s).resolve())
    a=p.parse_args()
    frozen=a.out/"rho_shape-freeze.json"; seal=a.out/"rho_shape-seal.json"
    specs=(HERE/"rho_shape-protocol.json",HERE/"rho_shape-confirmation.json",HERE/"rho_shape.rs",
           HERE/"rho_shape_build.py",HERE/"rho_shape_check.py",Path(__file__),a.build/"build.json",
           a.grid,HERE/"hybrid_shape-inputs.tsv",HERE/"hybrid_shape-policy.cfg",HERE/"shape_budget-inputs.tsv")
    hashes={f.name:digest(f) for f in specs}
    assert all(digest(a.build/name)==val for name,val in json.loads((a.build/"build.json").read_text()).items())
    if a.op=="freeze":
        a.out.mkdir()
        new_panel(a.libpari,a.out/"rho_shape-c-inputs.tsv")
        frozen.write_text(json.dumps(hashes,indent=2)+"\n")
    else:
        assert hashes==json.loads(frozen.read_text())
        if a.op=="train":measure(a,"train",TRAIN)
        elif a.op=="fit":fit(a)
        elif a.op=="summary":summarize(a)
        else:
            paths=(a.out/"rho_shape-policy.cfg",a.ecm_cfg,a.ecm_build/"build.json",a.out/"rho_shape-c-inputs.tsv")
            pins={p.name:digest(p) for p in paths}
            if a.op=="seal":seal.write_text(json.dumps(pins,indent=2)+"\n")
            elif a.op=="confirm":
                assert pins==json.loads(seal.read_text())
                for panel in ("confirm_b","confirm_c"):measure(a,panel,CONFIRM)
