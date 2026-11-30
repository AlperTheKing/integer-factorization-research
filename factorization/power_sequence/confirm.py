"""Fresh G/H confirmation restricted to the preregistered E/F primary family."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import random
from statistics import mean, median

from broad_panels import make_case
from broad_run import ARMS as ORIGINAL, BROAD, SEQ, WIDE, BATCH
from panels import HERE, PREVIOUS, PARI_LIB, Pari, read_rows, save_rows
from run import DRIVER, RUST, A4, IMAGE, BRENT, COMBINED, manifest, measure, freeze
from refined_run import OUT, NEW

SEEDS={"g":3182177, "h":3182441}
MAPPED=OUT/"libmapped_prime.dylib"
TABLE=OUT/"primorial-28.limbs"
METHODS=("broad_full_brent","refined","brent8k","ecmwide","pari","brent","gcd16_brent",
         "mapped_prefix","mapped_whole","broad_full")
CONVENTIONAL=("brent8k","ecmwide","pari","brent","gcd16_brent","mapped_prefix","mapped_whole")
ARMS={**{m:ORIGINAL[m] for m in METHODS if m in ORIGINAL},
      "mapped_prefix":("res1",MAPPED),"mapped_whole":("res2",MAPPED)}
ARMS={m:ARMS[m] for m in METHODS}
CAPS=(1,)
ROTATIONS=3
BOOTSTRAP=10000


def previous():
    return [*(PREVIOUS/f"{n}_inputs.tsv.gz" for n in ("first","repeat","route1","route2","witness1","witness2")),
            *(HERE/f"{n}_inputs.tsv.gz" for n in "abcdef")]


def design():
    paths=previous()
    config=manifest([HERE/"confirm.py",HERE/"confirm_protocol.md",HERE/"broad_panels.py",
                     HERE/"panels.py",HERE/"run.py",HERE/"broad_image_build.json",*paths],ARMS,CAPS,ROTATIONS)
    config.update(seeds=SEEDS,formal_per_cell=8,warm_per_cell=1,paired_bootstrap=BOOTSTRAP,prior_moduli=1596)
    return config


def generate():
    freeze(HERE/"confirm_design.json",design())
    seen={r["n_hex"] for path in previous() for r in read_rows(path)}
    assert len(seen)==1596
    cert=Pari(PARI_LIB)
    try:
        for name,seed in SEEDS.items():
            rows=[]
            for cell,width in enumerate((21,23,25,27)):
                for i in range(9):
                    rng=random.Random(f"prime-multiplier-confirmation-v1/{seed}/{cell}/{i}")
                    for attempt in range(100):
                        stack=cert.lib.get_avma()
                        try:
                            n,parts,s,base,k=make_case(rng,"large-base",cell,cert)
                            assert n==math.prod(p**e for p,e in parts.items())==s*base**k
                            assert all(cert.lib.isprime(cert.lib.strtoi(str(p).encode())) for p in parts)
                            assert sorted(p.bit_length() for p in parts if p!=s)==[31,33]
                        finally:
                            cert.lib.set_avma(stack)
                        hx=f"{n:x}"
                        if hx not in seen:break
                    else:raise RuntimeError("exhausted unseen input draws")
                    assert s.bit_length()==width and 5<=k<=96 and parts[s]==1
                    seen.add(hx)
                    rows.append(dict(id=f"{name}-large-base-{width}-{i}",role="formal" if i<8 else "warm",
                                     cell=cell,family="large-base",bits=n.bit_length(),n_hex=hx,
                                     max_exponent=1,s=s,b=base,k=k,
                                     factors=",".join(f"{p:x}^{v}" for p,v in sorted(parts.items()))))
            save_rows(HERE/f"{name}_inputs.tsv.gz",rows)
            print(name,len(rows),len(seen),flush=True)
    finally:
        cert.lib.pari_close()


def frozen():
    assert json.loads((HERE/"confirm_design.json").read_text())==design()
    gen=HERE/"mapped_prime_generation.json"
    paths=[DRIVER,RUST,A4,IMAGE,BRENT,COMBINED,NEW,BROAD,SEQ,WIDE,BATCH,MAPPED,TABLE,
           HERE/"broad_image_build.json",HERE/"mapped_prime_build.json",gen,HERE/"confirm_design.json",
           HERE/"valuation_build.json",HERE/"broad_sequence_build.json",*(HERE/f"{n}_inputs.tsv.gz" for n in SEEDS)]
    config=manifest(paths,ARMS,CAPS,ROTATIONS)
    # Confirm host artifact against its immutable offline generator receipt.
    if config["hashes"][TABLE.name] not in gen.read_text():raise ValueError("wrong mapped table")
    return config


def analyze(name):
    pins=json.loads((HERE/"confirm_pins.json").read_text())
    assert sha256((HERE/f"{name}_inputs.tsv.gz").read_bytes()).hexdigest()==pins["hashes"][f"{name}_inputs.tsv.gz"]
    raw=read_rows(HERE/f"{name}_calls.tsv.gz"); blocks=read_rows(HERE/f"{name}_blocks.tsv")
    inp=read_rows(HERE/f"{name}_inputs.tsv.gz"); labels={r["id"]:r for r in inp}
    coverage=set(json.loads((HERE/"broad_image_build.json").read_text())["schedules"][1]["covered"])
    source=[r for r in inp if r["role"]=="formal"]
    assert len(labels)==36 and len(source)==32
    assert len(raw)==36*ROTATIONS*len(METHODS)
    assert {(int(r["rotation"]),r["method"],int(r["cap"])) for r in blocks}=={
        (t,m,1) for t in range(ROTATIONS) for m in METHODS}
    assert len(blocks)==len(METHODS)*ROTATIONS
    by=defaultdict(list);resources=defaultdict(list);counts=Counter()
    for r in blocks:resources[r["method"]].append(r)
    for r in raw:
        c=labels[r["id"]];m=r["method"];n=int(c["n_hex"],16);d=int(r["divisor_hex"],16)
        assert r["role"]==c["role"] and r["output_sha256"]==sha256(c["factors"].encode()).hexdigest()
        assert int(r["calls"])==3 and int(r["cap"])==1 and int(r["attempt"])==int(m!="pari")
        assert not d or 1<d<n and n%d==0
        if m=="broad_full" or (m=="broad_full_brent" and int(c["k"]) in coverage):
            assert d==(int(c["s"]) if int(c["k"]) in coverage else 0)
        by[c["id"],m].append(r);counts[c["role"]+"_requests"]+=1;counts[c["role"]+"_A4"]+=int(r["calls"])
    assert len(by)==len(labels)*len(METHODS)
    assert all(sorted(int(r["rotation"]) for r in xs)==list(range(ROTATIONS)) for xs in by.values())
    metrics=("wall","cpu","search","factor","a4","stage")
    vals={(ident,m):{k:median(int(r[k+"_ns"]) for r in xs) for k in metrics} for (ident,m),xs in by.items()}
    ordered=[r["id"] for r in source]
    covered=[r["id"] for r in source if int(r["k"]) in coverage]
    subsets={"all":ordered,"covered":covered,"outside":[i for i in ordered if i not in covered]}
    strata=[]
    for cell in range(4):
        members=[i for i,c in enumerate(source) if int(c["cell"])==cell]
        assert len(members)==8
        strata.append(members)
    # Generate shared within-cell resampling multiplicities across all comparisons.
    rng=random.Random(f"confirm-percentile-v1/{name}")
    draws=[[rng.choice(z) for z in strata for _ in z] for _ in range(BOOTSTRAP)]
    result=[]; boots={}
    for method in METHODS:
        all_y=[vals[i,method]["wall"] for i in ordered]
        boots[method]=[sum(all_y[j] for j in draw) for draw in draws]
        for label,ids in subsets.items():
            if not ids:continue
            xs=[r for i in ids for r in by[i,method]]
            rec=dict(method=method,group=label,inputs=len(ids),calls=len(xs),
                     hits=sum(int(r["divisor_hex"],16)!=0 for r in xs),
                     recovered_s=sum(int(r["divisor_hex"],16)==int(labels[r["id"]]["s"]) for r in xs),
                     setup_ms=round(median(int(r["setup_ns"]) for r in resources[method])/1e6,6),
                     peak_MiB=round(max(int(r["peak_rss"]) for r in resources[method])/2**20,6))
            for k in metrics:rec[k+"_us"]=round(mean(vals[i,method][k] for i in ids)/1000,6)
            result.append(rec)
    ratios=[];cand="broad_full_brent"
    for m in METHODS:
        if m==cand:continue
        a=[vals[i,m]["wall"] for i in ordered];b=[vals[i,cand]["wall"] for i in ordered]
        paired=sorted(x/y for x,y in zip(boots[m],boots[cand]))
        ratios.append(dict(reference=m,candidate=cand,n=len(a),ratio=round(sum(a)/sum(b),6),
                           low95=round(paired[249],6),high95=round(paired[9749],6),
                           candidate_wins=sum(x>y for x,y in zip(a,b))))
    best=lambda names:min(names,key=lambda m:sum(vals[i,m]["wall"] for i in ordered))
    receipt=dict(counts=counts,coverage_uniform_5_96=sum(e in coverage for e in range(5,97)),
                 possible_degrees=92,measured_covered=len(covered),measured_inputs=32,
                 coverage_by_width={str((21,23,25,27)[j]):sum(source[i]["id"] in covered for i in cell)
                                    for j,cell in enumerate(strata)},
                 fastest_other=best([m for m in METHODS if m!=cand]),fastest_conventional=best(CONVENTIONAL))
    save_rows(HERE/f"{name}_summary.tsv",result);save_rows(HERE/f"{name}_ratios.tsv",ratios)
    (HERE/f"{name}_audit.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(name,receipt)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("generate","freeze","g","h","analyze"))
    action=p.parse_args().action
    if action=="generate":generate()
    elif action=="freeze":freeze(HERE/"confirm_pins.json",frozen())
    elif action=="analyze":
        for name in SEEDS:analyze(name)
    else:
        assert json.loads((HERE/"confirm_pins.json").read_text())==frozen()
        measure(action,SEEDS[action],ARMS,CAPS,ROTATIONS,read_rows(HERE/f"{action}_inputs.tsv.gz"),HERE,"confirm")
