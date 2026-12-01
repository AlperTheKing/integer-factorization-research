"""Run and resume the frozen resident and fresh-process comparisons."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import random
import sys

from build import HERE, PANEL, PANEL_SHA, WORKERS, sha, source_check

sys.path.insert(0,str(WORKERS.parent.parent/"reference104/early_square"))
from confirm import A4, dispatch, parse

RESIDENT = (("native_q8",1),("scalar_q8",1),("upstream",1),("tifa",1),("root_cache",1),("yama",1),
            ("coop_native",2),("coop_scalar",2),("matched",2),("root_cache",2),("tifa",2),("yama",2),
            ("upstream_threaded",2))
COLD = (("native_q8",1),("upstream",1),("coop_native",2),("root_cache",2),("upstream_threaded",2))
ARCHIVE = HERE/"receipts.jsonl.gz"


def schedule(phase):
    source_check(PANEL,PANEL_SHA)
    with PANEL.open() as f:
        inputs=list(csv.DictReader(f,delimiter="\t"))
    cells=sorted({(r["bits"],r["seed"]) for r in inputs})
    for rep in range(3):
        ordered=cells.copy()
        random.Random(f"holdout/cell/{phase}/{rep}").shuffle(ordered)
        for bits,seed in ordered:
            subset=[r for r in inputs if (r["bits"],r["seed"])==(bits,seed)]
            warm,=(r for r in subset if r["group"]=="warm")
            cases=[r for r in subset if r["group"]=="balanced"]
            assert len(cases)==3
            random.Random(f"holdout/cases/{phase}/{rep}/{bits}/{seed}").shuffle(cases)
            requests=([warm,*cases],) if phase=="warm" else [[r] for r in cases]
            for slot,rows in enumerate(requests):
                arms=list(RESIDENT if phase=="warm" else COLD)
                random.Random(f"holdout/arms/{phase}/{rep}/{bits}/{seed}/{slot}").shuffle(arms)
                for arm,workers in arms:
                    yield dict(phase=phase,repeat=rep,bits=int(bits),seed=seed,slot=slot,arm=arm,workers=workers),rows


def mounts():
    base=Path(os.environ.get("FAMILY_BUILDS","/private/tmp"))
    generators=json.loads((HERE/"build.json").read_text())
    official=json.loads((HERE/"references/pins.json").read_text())
    old=json.loads((WORKERS.parent/"family_order/bench/pins.json").read_text())
    upstream=base/"vo-holdout-upstream"
    dirs={a:base/"vo-independent-holdout"/a for a in ("native_q8","scalar_q8","coop_native","coop_scalar")}
    dirs.update(upstream=upstream/"serial",upstream_threaded=upstream/"threaded",
                tifa=base/"qs-widersign-moment/balanced",matched=base/"qs-early-square/stock",
                root_cache=base/"qs-family-roots/q9",yama=base/"qs-early-square-yama")
    runner=base/"qs-early-square-runner/runner"
    source_check(runner,old["runner"])
    source_check(A4,old["A4"])
    assert PANEL_SHA==generators["panel"]
    hashes=dict(runner=sha(runner),A4=sha(A4),inputs=PANEL_SHA,protocol=sha(HERE/"protocol.md"),
                scheduler=sha(Path(__file__)),reference_pins=sha(HERE/"references/pins.json"))
    for arm,directory in dirs.items():
        files=sorted(directory.glob("*.dylib"))
        assert directory/"retained.dylib" in files
        for f in files:
            if arm in generators["outputs"]:
                expected=generators["outputs"][arm]
            elif arm.startswith("upstream"):
                expected=official["outputs"]["serial" if arm=="upstream" else "threaded"]
            else:
                key="msiqs" if arm=="matched" else arm
                expected=old[f"{key}/{f.name}"]
            source_check(f,expected)
            hashes[f"{arm}/{f.name}"]=expected
    return runner,dirs,hashes


def read_records():
    if not ARCHIVE.exists():
        return []
    with gzip.open(ARCHIVE,"rt") as f:
        return [json.loads(line) for line in f]


def checkpoint(records):
    text="".join(json.dumps(r,separators=(",",":"))+"\n" for r in records)
    tmp=ARCHIVE.with_suffix(".partial")
    tmp.write_bytes(gzip.compress(text.encode(),mtime=0))
    tmp.replace(ARCHIVE)


def identity(record):
    return tuple(record[k] for k in ("phase","repeat","bits","seed","slot","arm","workers"))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=("warm","cold","check"))
    args=parser.parse_args()
    runner,dirs,pins=mounts()
    records=read_records()
    pinfile=HERE/"pins.json"
    if records:
        assert json.loads(pinfile.read_text())==pins,"binary or scheduler changed after capture"
    else:
        pinfile.write_text(json.dumps(pins,indent=2,sort_keys=True)+"\n")
    if args.phase=="check":
        return
    seen={identity(r) for r in records}
    assert len(seen)==len(records)
    count=0
    for spec,rows in schedule(args.phase):
        count+=1
        key=identity(spec)
        if key in seen:
            continue
        b={k:spec[k] for k in ("repeat","bits","arm","workers")}
        rec=dispatch(runner,dirs[b["arm"]],b,rows,None)
        obs,errors=parse(b,rows,rec["lines"])
        record=dict(**spec,requests=[r["n_hex"] for r in rows],**rec,valid=len(obs),errors=errors)
        records.append(record)
        seen.add(key)
        checkpoint(records)
        if errors or rec["status"]!="0":
            print("FAILED",key,rec["status"],errors,flush=True)
        if count%30==0:
            print(f"{args.phase} {count} blocks",flush=True)
    failures=[r for r in records if r["status"]!="0" or r["errors"]]
    if failures:
        raise SystemExit(f"{len(failures)} recorded failures; see raw receipts")
    print(f"{args.phase} verified {count} blocks",flush=True)


if __name__=="__main__":
    main()
