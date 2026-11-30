"""Generate the fresh hybrid panels and measure all arms in the frozen design."""
import argparse
import itertools
import json
import math
from pathlib import Path
import random
import subprocess
import sys

import panel
from panel_paths import A4, RUST, PARI_LIB
from trace_check_atoms import Pari
from study import freeze, read_rows, save_rows, sha

HERE = Path(__file__).resolve().parent
DRIVER = Path("/private/tmp/factor-power-hybrid/driver")
SEEDS = {"route1":2410649, "route2":2410973}
METHODS = ("direct", "parifull", "hrust", "hflint", "hpari", "hgmp")
ROSTER = tuple(itertools.product((1,2),METHODS))
ROTATIONS = 5


def generate():
    old = {int(r["n_hex"],16) for name in ("first","repeat")
           for r in read_rows(HERE/f"{name}_inputs.tsv.gz")}
    assert len(old)==370
    oracle = Pari(PARI_LIB)
    try:
        for name, seed in SEEDS.items():
            inputs = []
            for width in panel.SHORT_WIDTHS+panel.LONG_WIDTHS:
                for family in panel.SHORT if width in panel.SHORT_WIDTHS else panel.LONG:
                    for i in range(5):
                        rng = random.Random(f"decompose-router/{seed}/{width}/{family}/{i}")
                        for _ in range(2000):
                            stack = oracle.lib.get_avma()
                            try:
                                n, parts = panel.make_input(width,family,i,rng,oracle)
                                assert math.prod(p**e for p,e in parts.items())==n
                                assert all(oracle.lib.isprime(oracle.lib.strtoi(str(p).encode())) for p in parts)
                            finally:
                                oracle.lib.set_avma(stack)
                            if n not in old:
                                break
                        else:
                            raise ValueError(f"exhausted {family}/{width} candidates")
                        old.add(n)
                        assert width <= n.bit_length() <= width + (56 if width in panel.LONG_WIDTHS else 0)
                        inputs.append(dict(id=f"{name}-{width}-{family}-{i}",role="formal" if i<4 else "warm",
                            width=width,bits=n.bit_length(),family=family,n_hex=f"{n:x}",
                            max_exponent=math.gcd(*parts.values()),
                            factors=",".join(f"{p:x}^{e}" for p,e in sorted(parts.items()))))
            save_rows(HERE/f"{name}_inputs.tsv.gz",inputs)
            print(name,len(inputs),len(old))
    finally:
        oracle.lib.pari_close()


def pins():
    files = [DRIVER,RUST,A4, HERE/"route_study.py",HERE/"route_protocol.md",HERE/"panel.py",
             HERE/"first_inputs.tsv.gz",HERE/"repeat_inputs.tsv.gz",
             *(HERE/f"{name}_inputs.tsv.gz" for name in SEEDS)]
    return dict(files={p.name:sha(p.read_bytes()) for p in files},methods=list(METHODS),
                seeds=SEEDS,rotations=ROTATIONS,worker_caps=[1,2])


def measure(name):
    if json.loads((HERE/"route_pins.json").read_text())!=pins():
        raise ValueError("router or input changed since freeze")
    cases = read_rows(HERE/f"{name}_inputs.tsv.gz")
    calls, blocks = [], []
    for rotation in range(ROTATIONS):
        rng = random.Random(f"power-selector/{SEEDS[name]}/{rotation}")
        warm, formal = ([c for c in cases if c["role"]==x] for x in ("warm","formal"))
        rng.shuffle(warm)
        rng.shuffle(formal)
        order = warm+formal
        stdin = "".join(c["n_hex"]+"\n" for c in order)
        arms = list(ROSTER)
        rng.shuffle(arms)
        for index,(cap,method) in enumerate(arms):
            command = [str(DRIVER),method,str(cap),str(RUST),str(A4)]
            result = subprocess.run(command,input=stdin,capture_output=True,text=True,timeout=180)
            if result.returncode:
                raise ValueError(f"{method}/{cap}: {result.stderr}, {result.stdout[-500:]}")
            first,*rows,last = result.stdout.splitlines()
            tag,setup,rss = first.split("\t")
            last_tag,peak = last.split("\t")
            assert (tag,last_tag,len(rows))==("setup","rss",len(order))
            blocks.append(dict(rotation=rotation,order=index,cap=cap,method=method,setup_ns=setup,
                               initial_rss=rss,peak_rss=peak))
            for line,c in zip(rows,order,strict=True):
                tag,wall,cpu,stage,factor,a4,e,nchecks,vec = line.split("\t")
                assert tag=="row" and int(wall)>0 and vec==c["factors"], (method,c["id"],line)
                assert int(nchecks)==len(vec.split(","))
                assert int(e)==(1 if method in ("direct","parifull") else int(c["max_exponent"]))
                calls.append(dict(id=c["id"],role=c["role"],cap=cap,method=method,rotation=rotation,
                    wall_ns=wall,cpu_ns=cpu,stage_ns=stage,factor_ns=factor,a4_ns=a4,exponent=e,
                    calls=nchecks,output_sha256=sha(vec.encode())))
        print(name,"rotation",rotation+1,"/",ROTATIONS,flush=True)
    save_rows(HERE/f"{name}_calls.tsv.gz",calls)
    save_rows(HERE/f"{name}_blocks.tsv",blocks)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("generate","freeze",*SEEDS))
    action=parser.parse_args().action
    if action=="generate":
        generate()
    elif action=="freeze":
        freeze(HERE/"route_pins.json",pins())
    else:
        measure(action)
