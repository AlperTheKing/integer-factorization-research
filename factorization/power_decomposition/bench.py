"""Time resident solvers on the frozen panel, checking every output."""
import argparse
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "smooth_adaptive"))
from study import freeze, read_rows, save_rows, sha
from panel_paths import A4, DRIVER, RUST

METHODS = ("direct", "parifull", "flint", "pari", "rust0", "rust1")
SEEDS = {"first": 2315071, "repeat": 2315297}
ROSTER = tuple(itertools.product((1, 2), METHODS))
ROTATIONS = 5
INPUTS = {name: HERE / f"{name}_inputs.tsv.gz" for name in SEEDS}


def pins():
    files = (DRIVER, RUST, A4, *INPUTS.values(), HERE/"bench.py", HERE/"panel.py", HERE/"protocol.md",
             HERE/"panel_paths.py", HERE/"analysis.py")
    return {"sha256": {f.name: sha(f.read_bytes()) for f in files}, "methods": list(METHODS),
            "seeds": SEEDS, "caps": [1, 2], "rotations": ROTATIONS}


def run_panel(panel):
    if pins() != json.loads((HERE/"pins.json").read_text()):
        raise ValueError("benchmark setup differs from frozen hashes")
    inputs = read_rows(INPUTS[panel])
    observations, blocks = [], []
    for rotation in range(ROTATIONS):
        rng = random.Random(f"power-factor-run/{SEEDS[panel]}/{rotation}")
        warm, formal = ([r for r in inputs if r["role"]==role] for role in ("warm","formal"))
        rng.shuffle(warm)
        rng.shuffle(formal)
        stream = warm + formal
        data = "".join(r["n_hex"]+"\n" for r in stream)
        roster = list(ROSTER)
        rng.shuffle(roster)
        for order, (cap, method) in enumerate(roster):
            cmd = [str(DRIVER), method, str(cap), str(RUST), str(A4)]
            proc = subprocess.run(cmd,input=data,text=True,capture_output=True,timeout=180)
            if proc.returncode:
                raise ValueError(f"{method}/{cap} failed ({proc.returncode}): {proc.stderr} {proc.stdout[-400:]}")
            out = proc.stdout.splitlines()
            setup, *work, rss = out
            tag, setup_ns, initial_rss = setup.split("\t")
            tag_end, peak_rss = rss.split("\t")
            assert (tag,tag_end)==("setup","rss") and len(work)==len(stream)
            blocks.append(dict(rotation=rotation,order=order,cap=cap,method=method,setup_ns=setup_ns,
                               initial_rss=initial_rss,peak_rss=peak_rss))
            for line, case in zip(work, stream, strict=True):
                tag,wall,cpu,stage,factor,a4,exponent,calls,vector = line.split("\t")
                expected = case["factors"]
                assert tag=="row" and vector==expected, (case["id"],method,line)
                assert int(calls)==len(expected.split(",")) and int(wall)>0
                assert int(exponent)==(1 if method in ("direct","parifull") else int(case["max_exponent"]))
                observations.append(dict(id=case["id"],role=case["role"],cap=cap,method=method,
                    rotation=rotation,wall_ns=wall,cpu_ns=cpu,stage_ns=stage,factor_ns=factor,
                    a4_ns=a4,exponent=exponent,calls=calls,output_sha256=sha(vector.encode())))
        print(panel,"rotation",rotation+1,"/",ROTATIONS,flush=True)
    save_rows(HERE/f"{panel}_calls.tsv.gz", observations)
    save_rows(HERE/f"{panel}_blocks.tsv", blocks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("freeze",*SEEDS))
    args=parser.parse_args()
    if args.command=="freeze":
        freeze(HERE/"pins.json",pins())
    else:
        run_panel(args.command)
