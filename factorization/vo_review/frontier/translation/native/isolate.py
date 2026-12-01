"""Measure the isolated signed selector and the selector plus oriented factor-base scan."""
import argparse
import csv
import ctypes as C
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ARMS=("stock_default","selector_default","selector_root_default","stock_scalar","selector_scalar","selector_root_scalar")
PASSES=(8,2)
REPS=12


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    with (HERE.parent/"inputs.tsv").open() as f:
        ids=[int(r["idx"]) for r in csv.DictReader(f,delimiter="\t") if r["split"]=="fresh"]
    if ids!=list(range(31,61)): raise ValueError("unexpected holdout")
    tmp=a.out.resolve(); runner=tmp/"sweep.dylib"
    subprocess.run(["clang","-dynamiclib","-O3",str(HERE/"sweep.c"),"-o",str(runner)],check=True)
    sweep=C.CDLL(str(runner)).sweep
    sweep.argtypes=[C.c_void_p,C.c_void_p,C.POINTER(C.c_uint),C.c_size_t,C.c_uint,C.c_int]
    sweep.restype=C.c_uint64
    builds=json.loads((HERE/"build.json").read_text())["libraries"]
    libs={}
    for arm in ARMS:
        path=tmp/(arm+".dylib")
        if hashlib.sha256(path.read_bytes()).hexdigest()!=builds[path.name]:
            raise ValueError("binary differs")
        lib=C.CDLL(str(path))
        if not lib.fixture_init(): raise ValueError("init failed")
        lib.fixture_base_hash(0,1)
        libs[arm]=lib
    try:
        output=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
        output.writerow(["rep","phase","arm","inputs","passes","elapsed_ns","checksum"])
        for rep in range(REPS):
            rng=random.Random(0xC4A2+rep)
            order=ids.copy(); rng.shuffle(order)
            indices=(C.c_uint*len(ids))(*order)
            tasks=[(arm,phase) for arm in ARMS for phase in range(2)]
            rng.shuffle(tasks)
            sums={}
            for arm,phase in tasks:
                lib=libs[arm]
                arguments=(lib.fixture_rank,lib.fixture_base_hash,indices,len(order),PASSES[phase],phase)
                start=time.perf_counter_ns()
                total=sweep(*arguments)
                elapsed=time.perf_counter_ns()-start
                if sums.setdefault(phase,total)!=total:
                    raise ValueError((arm,phase,"checksum"))
                output.writerow((rep,["rank","rank_and_roots"][phase],arm,len(order),PASSES[phase],elapsed,total))
    finally:
        for lib in libs.values(): lib.fixture_close()


if __name__=="__main__": main()
