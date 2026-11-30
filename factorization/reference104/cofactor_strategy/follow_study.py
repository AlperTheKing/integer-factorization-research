"""Second independent trial of width-only prefixes with a retained TIFA tail."""

import argparse
import os
import random
import statistics
from collections import defaultdict
from pathlib import Path

from plan import execute
from study_setup import (HERE, REF, TRAIN, WIDTHS, SHAPES, INPUT_FIELDS, PARI, CADO, CROSS, EMPTY, GRID,
                         LIBRARIES, Cert, draw_candidate_prime, read, write, freeze, digest)
from study_run import dependencies, check_manifest, run_block

RUNNER = Path("/private/tmp/cofactor-general-01/runner")
SEEDS = {"i": 917633, "j": 917641}
ARMS = {"full_general": ["sequence-general", str(HERE/"follow-full.plan")],
        "cado_general": ["sequence-general", str(HERE/"follow-cado.plan")],
        "full_sieve": ["sequence", str(HERE/"study-full.plan")]}
ARMS.update({k: [k] for k in ("stock1","retained1","retained2","switch")})


def panel():
    seen = {int(r["n_hex"],16) for p in (TRAIN,HERE/"study-inputs.tsv") for r in read(p)}
    assert len(seen)==396+192
    cert = Cert(PARI)
    rows = []
    try:
        for group, seed in SEEDS.items():
            for width in WIDTHS:
                for shape in SHAPES:
                    small = width//2 if shape=="balanced" else int(shape[1:])
                    for i in range(8):
                        rng = random.Random(f"cofactor-general-v1:{seed}:{width}:{shape}:{i}")
                        while True:
                            p, q = sorted((draw_candidate_prime(small,rng), draw_candidate_prime(width-small,rng)))
                            n = p*q
                            if n.bit_length()==width and p!=q and n not in seen:
                                break
                        assert cert.prime(p) and cert.prime(q)
                        seen.add(n)
                        rows.append(dict(zip(INPUT_FIELDS,(group,seed,width,shape,i,f"{n:x}",f"{p:x}",f"{q:x}"))))
    finally:
        cert.close()
    assert len(rows)==192
    write(HERE/"follow-inputs.tsv",rows)


def pin():
    panel()
    deps = dependencies()
    for p in (RUNNER, PARI, HERE/"study-full.plan", HERE/"study-training.tsv.gz",HERE/"follow-protocol.md",
              HERE/"follow-inputs.tsv", Path(__file__), HERE/"follow_analyze.py"):
        deps[str(p)] = digest(p)
    freeze(HERE/"follow-freeze.json",dict(hashes=deps,arms=ARMS,seeds=SEEDS,horizon=4,probe_reps=3,blind_reps=4))


def measure(blind):
    check_manifest(HERE/"follow-freeze.json")
    historical = read(TRAIN)
    cases = read(HERE/"follow-inputs.tsv") if blind else [r for r in historical if r["panel"]!="warm"]
    commands = ARMS if blind else {"general":["probe","general"]}
    rows, rss = [], []
    for rep in range(4 if blind else 3):
        for width in WIDTHS:
            warm = [r for r in historical if r["panel"]=="warm" and int(r["bits"])==width]
            active = [r for r in cases if int(r["bits"])==width]
            random.Random(735043 + 23*rep + width).shuffle(active)
            items = warm + active
            body = "".join(r["n_hex"]+"\n" for r in items)
            order = list(commands)
            random.Random(835117 + width + 61*(rep%2)).shuffle(order)
            if rep>=2:
                order.reverse()
            env = dict(os.environ, **{k: str(v) for k,v in LIBRARIES.items()}, OMP_NUM_THREADS="1",
                       RAYON_NUM_THREADS="1",TIFA_TUNING_DIR=str(GRID.parent if width==96 else EMPTY))
            for slot, name in enumerate(order):
                args = commands[name]
                lines,peak = run_block([str(RUNNER),*args],body,env)
                for case,line in zip(items,lines,strict=True):
                    mode,n,p,q,ns,cpu,winner,hit = line.split()
                    assert (mode,n,p,q)==(args[0],case["n_hex"],case["p_hex"],case["q_hex"])
                    assert int(ns)>0 and int(cpu)>=0 and hit in ("0","1")
                    if not blind:
                        assert winner=="general" and hit=="1"
                    if case["panel"]!="warm":
                        rows.append(dict(panel=case["panel"],bits=width,shape=case["shape"],n_hex=n,stage=name,
                                         rep=rep,slot=slot,p_hex=p,q_hex=q,wall_ns=int(ns),cpu_ns=int(cpu),winner=winner,hit=hit))
                rss.append(dict(rep=rep,bits=width,slot=slot,stage=name,resident_peak_bytes=peak))
        print(f"{'blind' if blind else 'training'} complete repetition {rep+1}",flush=True)
    tag = "blind" if blind else "train"
    assert len(rows)==(192*len(ARMS)*4 if blind else 384*3)
    write(HERE/f"follow-{tag}-calls.tsv.gz",rows)
    write(HERE/f"follow-{tag}-rss.tsv",rss)
    return rows


def fit():
    medians = [r for r in read(HERE/"study-training.tsv.gz") if r["stage"]!="sieve"]
    fallback = defaultdict(list)
    for r in measure(False):
        fallback[r["n_hex"],r["bits"]].append(r["wall_ns"])
    assert len(fallback)==384
    for (n,bits),times in sorted(fallback.items()):
        assert len(times)==3
        # plan.py's reserved name for the complete terminal action is "sieve".
        medians.append(dict(n_hex=n,bits=bits,stage="sieve",hit=1,wall_ns=statistics.median(times)))
    sealed = [HERE/"follow-freeze.json", HERE/"follow-train-calls.tsv.gz"]
    for name,palette in (("full",CADO+CROSS),("cado",CADO)):
        path = HERE/f"follow-{name}-training.tsv.gz"
        write(path,[r for r in medians if r["stage"]=="sieve" or r["stage"] in palette])
        report,plan = HERE/f"follow-{name}-fit.tsv",HERE/f"follow-{name}.plan"
        execute(path,report,plan,4)
        sealed.extend((path,report,plan))
    freeze(HERE/"follow-seal.json",dict(hashes={str(p): digest(p) for p in sealed},
           terminal="reserved 'sieve' in plan.py tables equals measured probe general, deployed as retained1"))
    print("Follow-up plans sealed before blind timing.",flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=("pin","train","blind"))
    phase = parser.parse_args().phase
    if phase=="pin":
        pin()
    elif phase=="train":
        if (HERE/"follow-seal.json").exists():
            raise ValueError("follow-up already sealed")
        fit()
    else:
        check_manifest(HERE/"follow-seal.json")
        if (HERE/"follow-blind-calls.tsv.gz").exists():
            raise ValueError("follow-up already measured")
        measure(True)
