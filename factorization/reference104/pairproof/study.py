"""Rotate complete factor requests and exact/PRP checks on the same frozen inputs."""
import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from hybrid_shape_study import WIDTHS, read, write

PRIMARY = ("flint", "pari_guard", "stock_guard", "candidate", "a4", "a4_guard", "a4_exact")
ALL = (*PRIMARY, "pari", "stockproof", "sqft128", "mr128")
CORE = ("retained1", "retained2", "switch")
ARMS = [(engine, proof) for engine in ("replay", *CORE) for proof in ALL]
ARMS += [(engine, proof) for engine in ("stock1", "stock2", "sieve1", "sieve2", "race", "long2",
                                       "flint1", "parifactor1", "msiqs1")
         for proof in ("flint", "candidate", "a4", "a4_guard")]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_block(command, body, env):
    with tempfile.TemporaryFile() as src, tempfile.TemporaryFile() as dst, tempfile.TemporaryFile() as err:
        src.write(body.encode())
        src.seek(0)
        process = subprocess.Popen(command, stdin=src, stdout=dst, stderr=err, env=env)
        _, status, usage = os.wait4(process.pid, 0)
        process.returncode = os.waitstatus_to_exitcode(status)
        err.seek(0)
        errors = err.read()
        if process.returncode or errors:
            raise RuntimeError((command, process.returncode, errors[:1500]))
        dst.seek(0)
        return dst.read().decode().splitlines(), usage.ru_maxrss


def environment(a, width):
    return dict(os.environ, PAIRPROOF_LIB=str(a.candidate), STOCKPROOF_LIB=str(a.stock),
                A4PAIR_LIB=str(a.a4), PAIRPROOF_REFERENCES=str(a.reference),
                TIFA_TUNING_DIR=str(a.grid.parent if width == 96 else a.out/"empty"),
                OMP_NUM_THREADS="1", RAYON_NUM_THREADS="1")


def measure(a):
    cases = read(a.out/"inputs.tsv")
    rows, rss = [], []
    for rep in range(4):
        for width in WIDTHS:
            selected = [r for r in cases if int(r["bits"]) == width]
            warm = [r for r in selected if r["panel"] == "warm"]
            measured = [r for r in selected if r["panel"] != "warm"]
            inputs = warm + random.Random(735013 + width + 31*rep).sample(measured, len(measured))
            order = random.Random(735089 + width + rep%2).sample(ARMS, len(ARMS))
            if rep >= 2:
                order.reverse()
            for slot, (engine, proof) in enumerate(order):
                def request(r):
                    fields = [engine, r["n_hex"]]
                    if engine == "replay":
                        fields.extend([r["p_hex"], r["q_hex"]])
                    return " ".join(fields) + "\n"
                lines, peak = run_block([a.runner, proof], "".join(map(request, inputs)), environment(a, width))
                for r, line in zip(inputs, lines, strict=True):
                    method, n, p, q, ns, cpu = line.split()
                    assert (method, n, p, q) == (engine, r["n_hex"], r["p_hex"], r["q_hex"])
                    assert int(ns)>0 and int(cpu)>=0
                    if r["panel"] != "warm":
                        rows.append(dict(panel=r["panel"], bits=width, shape=r["shape"], n_hex=n,
                                         p_hex=p, q_hex=q, rep=rep, engine=engine, proof=proof,
                                         wall_ns=ns, cpu_ns=cpu))
                rss.append(dict(rep=rep, bits=width, slot=slot, engine=engine, proof=proof, peak_bytes=peak))
    write(a.out/"calls.tsv.gz", rows[0].keys(), rows)
    write(a.out/"rss.tsv", rss[0].keys(), rss)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("freeze", "measure"))
    for name in ("out", "runner", "candidate", "stock", "a4", "reference", "grid"):
        ap.add_argument(name, type=lambda s: Path(s).resolve())
    a = ap.parse_args()
    (a.out/"empty").mkdir(exist_ok=True)
    files = [a.out/"inputs.tsv", a.runner, a.candidate, a.stock, a.a4, a.grid,
             HERE/"panel.py", HERE/"study.py", HERE/"protocol.md", *sorted(a.reference.glob("*.dylib"))]
    meta = dict(arms=ARMS, repetitions=4, hashes={str(p):sha(p) for p in files})
    manifest = a.out/"freeze.json"
    if a.action == "freeze":
        manifest.write_text(json.dumps(meta, indent=2)+"\n")
    else:
        assert json.loads(manifest.read_text()) == json.loads(json.dumps(meta))
        measure(a)
