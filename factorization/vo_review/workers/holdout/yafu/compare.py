"""Paired stock YAFU and native VO208 endpoint measurements on the frozen holdout."""
import csv
import gzip
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from prepare import HERE, OUT, SOURCE, PANEL, PANEL_SHA, sha

sys.path.insert(0, str(HERE.parents[3] / "reference104/early_square"))
from confirm import A4, dispatch, parse

RUNNER = Path("/private/tmp/qs-early-square-runner/runner")
VO = Path("/private/tmp/vo-independent-holdout")
CONFIGS = (("native_q8", 1), ("coop_native", 2), ("yafu", 1), ("yafu", 2))
ARCHIVE = HERE / "receipts.jsonl.gz"


def fixtures():
    assert sha(PANEL) == PANEL_SHA
    with PANEL.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def schedule():
    rows = fixtures()
    cells = sorted({(r["bits"], r["seed"]) for r in rows})
    for rep in range(3):
        ordered = cells.copy()
        random.Random(f"holdout/cell/warm/{rep}").shuffle(ordered)
        for bits, seed in ordered:
            cell = [r for r in rows if (r["bits"], r["seed"]) == (bits, seed)]
            scored = [r for r in cell if r["group"] == "balanced"]
            warm, = [r for r in cell if r["group"] == "warm"]
            random.Random(f"holdout/cases/warm/{rep}/{bits}/{seed}").shuffle(scored)
            arms = list(CONFIGS)
            random.Random(f"yafu/arms/{rep}/{bits}/{seed}").shuffle(arms)
            for arm, cap in arms:
                yield dict(repeat=rep, bits=int(bits), arm=arm, workers=cap), seed, [warm, *scored]


def pins():
    main = json.loads((HERE.parent/"pins.json").read_text())
    library = OUT / "retained.dylib"
    built = json.loads((HERE/"build.json").read_text())["files"]
    required = {RUNNER:main["runner"], A4:main["A4"], PANEL:PANEL_SHA, library:built[str(library)]}
    for arm in ("native_q8", "coop_native"):
        file = VO/arm/"retained.dylib"
        required[file] = main[f"{arm}/retained.dylib"]
    for file, expected in required.items():
        assert sha(file) == expected, file
    return {**{str(p):h for p,h in required.items()}, "protocol":sha(HERE/"protocol.md"),
            "scheduler":sha(Path(__file__)), "build":sha(HERE/"build.json")}


def control():
    monitor = OUT / "monitor.dylib"
    subprocess.run(["clang", "-O2", "-dynamiclib", str(HERE/"monitor.c"), "-o", str(monitor)], check=True)
    warm = next(r for r in fixtures() if r["group"] == "warm")
    report = []
    for cap in (1, 2):
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "A4PAIR_LIB":str(A4), "PAIRPROOF_REFERENCES":str(OUT), "OMP_NUM_THREADS":"1",
                   "DYLD_INSERT_LIBRARIES": str(monitor)}
            proc = subprocess.run([RUNNER, f"retained{cap}"], input=warm["n_hex"]+"\n", text=True,
                                  capture_output=True, check=False, timeout=45, cwd=tmp, env=env)
            b = dict(repeat=0, bits=int(warm["bits"]), arm="yafu", workers=cap)
            valid, errors = parse(b, [warm], proc.stdout.splitlines())
            report.append(dict(workers=cap, service_exit=proc.returncode, service_stdout=proc.stdout,
                               service_stderr=proc.stderr, errors=errors, files=os.listdir(tmp)))
            (HERE/"controls.json").write_text(json.dumps(report,indent=2)+"\n")
            assert not errors and proc.returncode == 0 and len(valid) == 1, report[-1]
        with tempfile.TemporaryDirectory() as tmp:
            n = int(warm["n_hex"], 16)
            proc = subprocess.run([SOURCE/"siqs_demo","@","-threads",str(cap),"-seed","1779033703"],
                                  input=f"siqs({n})\n", text=True, capture_output=True, check=False,
                                  timeout=45, cwd=tmp)
            report[-1].update(cli_exit=proc.returncode, cli_stdout=proc.stdout, cli_stderr=proc.stderr)
            (HERE/"controls.json").write_text(json.dumps(report,indent=2)+"\n")
            assert proc.returncode == 0 and all(str(int(warm[k],16)) in proc.stdout for k in ("p_hex","q_hex")), report[-1]
    print("Both adapter and stock CLI warm controls completed")


def run():
    mounts = {"yafu":OUT,"native_q8":VO/"native_q8","coop_native":VO/"coop_native"}
    assert json.loads((HERE/"timing_pins.json").read_text()) == pins()
    records = []
    if ARCHIVE.exists():
        with gzip.open(ARCHIVE, "rt") as f:
            records = [json.loads(s) for s in f]
    for i, (b, seed, rows) in enumerate(schedule()):
        key = dict(**b,seed=seed,requests=[r["n_hex"] for r in rows])
        if i < len(records):
            assert all(records[i][k] == v for k,v in key.items())
            continue
        cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                result = dispatch(RUNNER, mounts[b["arm"]], b, rows, None)
                artifacts = os.listdir(tmp)
            finally:
                os.chdir(cwd)
        observed, errors = parse(b, rows, result["lines"])
        record = dict(**key, **result, valid=len(observed), errors=errors, files=artifacts)
        records.append(record)
        text = "".join(json.dumps(r,separators=(",",":"))+"\n" for r in records)
        draft = ARCHIVE.with_suffix(".partial")
        draft.write_bytes(gzip.compress(text.encode(),mtime=0))
        draft.replace(ARCHIVE)
        if errors or result["status"] != "0":
            print("Failure", key, result["status"], errors, flush=True)
        if (i+1) % 12 == 0:
            print(f"{i+1}/72 blocks",flush=True)
    assert len(records) == 72 and all(r["status"]=="0" and not r["errors"] for r in records)


if __name__ == "__main__":
    action, = sys.argv[1:]
    if action == "pins":
        (HERE/"timing_pins.json").write_text(json.dumps(pins(),indent=2)+"\n")
    elif action == "control":
        control()
    elif action == "run":
        run()
    else:
        raise ValueError(action)
