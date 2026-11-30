"""Pin dependencies, profile the training palette, then time the three sealed plans."""

import argparse
import json
import os
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

from study_setup import (HERE, REF, TRAIN, RUNNER, GRID, EMPTY, LIBRARIES, WIDTHS,
                         CADO, CROSS, PALETTES, ARMS, digest, read, write, freeze)
from plan import execute

sys.path.insert(0, str(REF / "pairproof"))
from study import run_block


def dependencies():
    paths = [RUNNER, GRID, HERE/"study-corpus-freeze.json", HERE/"study-inputs.tsv", TRAIN,
             HERE/"study_run.py", HERE/"study_setup.py", HERE/"plan.py", HERE/"study-protocol.md",
             RUNNER.parent/"engine-build.json", REF/"pairproof/study.py",
             Path("/private/tmp/shape-race-build-01/libracenative.dylib"),
             Path("/private/tmp/asal-flint-dev/prefix/lib/libflint.25.0.dylib"),
             Path("/opt/homebrew/opt/gmp/lib/libgmp.10.dylib"),
             Path("/opt/homebrew/opt/mpfr/lib/libmpfr.6.dylib"),
             Path("/opt/homebrew/opt/libmpc/lib/libmpc.3.dylib")]
    for p in LIBRARIES.values():
        paths.extend(sorted(p.glob("*.dylib")) if p.is_dir() else [p])
    return {str(p): digest(p) for p in paths}


def check_manifest(path):
    with path.open() as stream:
        manifest = json.load(stream)
    for name, expected in manifest["hashes"].items():
        if digest(Path(name)) != expected:
            raise RuntimeError(f"frozen dependency changed: {name}")


def pin():
    check_manifest(HERE/"study-corpus-freeze.json")
    EMPTY.mkdir(exist_ok=True)
    if any(EMPTY.iterdir()):
        raise ValueError(f"nonempty tuning directory {EMPTY}")
    meta = dict(hashes=dependencies(), validation="Both reported factors checked against PARI labels; complete modes additionally call A4 v2 on both in the clock",
                machine=os.uname()._asdict() if hasattr(os.uname(), "_asdict") else list(os.uname()),
                reference_states="same grid for all at 96, empty tuning directory at larger widths", stage_horizon=4)
    freeze(HERE/"study-binaries-freeze.json", meta)


def measured_blocks(train):
    check_manifest(HERE/"study-binaries-freeze.json")
    historical = read(TRAIN)
    measured = [r for r in historical if r["panel"] != "warm"] if train else read(HERE/"study-inputs.tsv")
    commands = {s: ["probe", s] for s in (*CADO, *CROSS, "sieve")} if train else ARMS
    rows, rss = [], []
    for rep in range(3 if train else 4):
        for width in WIDTHS:
            warm = [r for r in historical if r["panel"] == "warm" and int(r["bits"]) == width]
            cases = [r for r in measured if int(r["bits"]) == width]
            random.Random(1234091 + 83*rep + width).shuffle(cases)
            items = warm + cases
            body = "".join(r["n_hex"] + "\n" for r in items)
            names = list(commands)
            if train:
                random.Random(2230121 + width).shuffle(names)
                shift = rep * len(names) // 3
                names = names[shift:] + names[:shift]
            else:
                random.Random(557021 + width + 73 * (rep % 2)).shuffle(names)
                if rep >= 2:
                    names.reverse()
            env = dict(os.environ, **{k: str(v) for k,v in LIBRARIES.items()},
                       TIFA_TUNING_DIR=str(GRID.parent if width == 96 else EMPTY),
                       OMP_NUM_THREADS="1", RAYON_NUM_THREADS="1")
            for slot, name in enumerate(names):
                command = commands[name]
                lines, peak = run_block([str(RUNNER), *command], body, env)
                assert len(lines) == len(items)
                for case, line in zip(items, lines):
                    mode, n, p, q, ns, cpu, winner, hit = line.split()
                    assert mode == command[0] and n == case["n_hex"]
                    assert int(ns)>0 and int(cpu)>=0 and hit in ("0", "1")
                    if train and hit == "0":
                        assert (p, q, winner) == ("0", "0", "miss") and name!="sieve"
                    else:
                        assert (p, q) == (case["p_hex"], case["q_hex"]), (name, n, p, q)
                    if case["panel"] != "warm":
                        rows.append(dict(panel=case["panel"], bits=width, shape=case["shape"], n_hex=n,
                                         rep=rep, slot=slot, stage=name, p_hex=p, q_hex=q,
                                         hit=hit, winner=winner, wall_ns=int(ns), cpu_ns=int(cpu)))
                rss.append(dict(rep=rep,bits=width,slot=slot,stage=name,resident_peak_bytes=peak))
            print(f"{'train' if train else 'blind'} repetition {rep+1}, {width} bits complete", flush=True)
    assert len(rows) == (384*3*13 if train else 192*4*len(ARMS))
    key = "train" if train else "blind"
    write(HERE/f"study-{key}-calls.tsv.gz", rows)
    write(HERE/f"study-{key}-rss.tsv", rss)
    return rows


def fit(rows):
    measurements = defaultdict(list)
    for row in rows:
        measurements[row["n_hex"], row["bits"], row["stage"]].append(row)
    medians = []
    for (n, bits, stage), repeats in sorted(measurements.items()):
        hits = {r["hit"] for r in repeats}
        assert len(hits)==1 and len(repeats)==3 and {r["rep"] for r in repeats}=={0,1,2}
        medians.append(dict(n_hex=n,bits=bits,stage=stage,hit=hits.pop(),
                            wall_ns=statistics.median(r["wall_ns"] for r in repeats)))
    shared = HERE/"study-training.tsv.gz"
    write(shared, medians)
    sealed = [shared, HERE/"study-binaries-freeze.json", HERE/"study-inputs.tsv"]
    for name, palette in PALETTES.items():
        training = shared
        if name != "full":
            training = HERE/f"study-{name}-training.tsv.gz"
            write(training, [r for r in medians if r["stage"]=="sieve" or r["stage"] in palette])
        report, schedule = HERE/f"study-{name}-fit.tsv", HERE/f"study-{name}.plan"
        execute(training, report, schedule, 4)
        sealed.extend([report,schedule])
    freeze(HERE/"study-plan-seal.json", dict(hashes={str(p):digest(p) for p in sealed}))
    print("Three policies frozen before blind timing.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("pin","train","blind"))
    phase = parser.parse_args().phase
    if phase == "pin":
        pin()
    elif phase == "train":
        if (HERE/"study-plan-seal.json").exists():
            raise ValueError("sealed plans already exist")
        fit(measured_blocks(True))
    else:
        check_manifest(HERE/"study-plan-seal.json")
        if (HERE/"study-blind-calls.tsv.gz").exists():
            raise ValueError("blind measurements already exist")
        measured_blocks(False)


if __name__ == "__main__":
    main()
