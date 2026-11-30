"""Time complete bounded small-factor extraction through both reported prime decisions."""
import argparse
import hashlib
import json
import math
import os
import random
from pathlib import Path
from study import HERE, read, run_block, sha, write

BITS = (512, 1024, 2048, 4096, 8192)
PROBABLE = ("a4", "mr128", "sqft128")
EXACT = ("flint", "a4_exact", "pari")


def get_inputs(primality):
    dat = primality / "speedup/anchor4/data"
    index = {(r["panel"], r["line"]): r for r in
             map(json.loads, (dat/"ecpp_index.jsonl").read_text().splitlines())}
    small = [p for p in range(1031, 2040) if all(p % j for j in range(2, math.isqrt(p)+1))]
    rows = []
    for bits in BITS:
        panel = f"holdout_{bits}"
        primes = (dat/(panel+".txt")).read_text().splitlines()
        rng = random.Random(736273+bits)
        count = 16 if len(primes)>=17 else 12
        indices = rng.sample(range(len(primes)), count+1)
        for pos, idx in enumerate(indices):
            raw = primes[idx].strip()
            label = index[panel,idx]
            assert label["n_sha256"] == hashlib.sha256(raw.encode()).hexdigest()
            assert label["pari_check"]=="valid" and label["bits"]==bits and label["links"]>0
            p, q = rng.choice(small), int(raw)
            assert q.bit_length()==bits
            rows.append(dict(idx=pos-1, bits=bits, source_line=idx, n_hex=f"{p*q:x}", p_hex=f"{p:x}",
                             q_hex=f"{q:x}", chain_sha256=label["chain_sha256"]))
    return rows


def measure(args, phase):
    inputs = read(args.out/"wide-inputs.tsv")
    groups = PROBABLE if phase=="probable" else EXACT
    out, rss = [], []
    env = dict(os.environ, A4PAIR_LIB=str(args.a4), OMP_NUM_THREADS="1")
    for bits in BITS:
        batch = [r for r in inputs if int(r["bits"])==bits]
        if phase=="exact":
            if bits>2048: continue
            batch = batch[:1+(2 if bits==2048 else 4)]
        for rep in range(3 if phase=="probable" else 1):
            take = [batch[0], *random.Random(736283+bits+rep).sample(batch[1:], len(batch)-1)]
            for offset in range(len(groups)):
                mode = groups[(offset+rep+BITS.index(bits))%len(groups)]
                lines, peak = run_block([args.runner, mode], "".join(r["n_hex"]+"\n" for r in take), env)
                for target, line in zip(take, lines, strict=True):
                    name,n,p,q,ns,cpu,ps,qs = line.split()
                    assert (name,n,p,q)==(mode,target["n_hex"],target["p_hex"],target["q_hex"])
                    assert int(ns)>0 and int(cpu)>0
                    assert ps in ("1","2") and qs in ("1","2")
                    if phase=="exact": assert ps==qs=="1"
                    if int(target["idx"])>=0:
                        out.append(dict(bits=bits,idx=target["idx"],proof=mode,rep=rep,
                                        n_hex=n,p_hex=p,q_hex=q,wall_ns=ns,cpu_ns=cpu,
                                        p_status=ps,q_status=qs))
                rss.append(dict(bits=bits,proof=mode,rep=rep,peak_bytes=peak))
    write(args.out/f"wide-{phase}-calls.tsv.gz",out[0].keys(),out)
    write(args.out/f"wide-{phase}-rss.tsv",rss[0].keys(),rss)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze","probable","exact"))
    for name in ("out","primality","runner","a4"):
        parser.add_argument(name,type=lambda s:Path(s).resolve())
    args=parser.parse_args()
    manifest=args.out/"wide-freeze.json"
    if args.action=="freeze":
        records=get_inputs(args.primality)
        write(args.out/"wide-inputs.tsv",records[0].keys(),records)
    pinned=[args.out/"wide-inputs.tsv",args.runner,args.a4,HERE/"wide_study.py",HERE/"protocol.md",
            HERE/"study.py",args.primality/"speedup/anchor4/data/ecpp_index.jsonl"]
    meta={str(p):sha(p) for p in pinned}
    if args.action=="freeze":
        manifest.write_text(json.dumps(meta, indent=2)+"\n")
    else:
        assert json.loads(manifest.read_text())==meta
        measure(args,args.action)
