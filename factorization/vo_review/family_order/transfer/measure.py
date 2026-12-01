"""Measure complete single-worker calls within each frozen input cell."""
import csv
import gzip
import json
import os
from pathlib import Path
import random
import sys

from build import ARMS, FIXTURE_SHA, HERE, sha

REF = HERE.parents[2]/"reference104"
sys.path.insert(0,str(REF/"early_square"))
from confirm import dispatch, parse
from wider_sign.study import A4


def mounts():
    original = json.loads((HERE.parent/"bench/pins.json").read_text())
    built = json.loads((HERE/"build.json").read_text())
    assert built["panel"] == sha(HERE/"inputs.tsv") == FIXTURE_SHA
    root = Path(os.environ.get("FAMILY_BUILDS","/private/tmp"))
    compiled = Path(os.environ.get("FAMILY_TRANSFER_BUILD",str(root/"family-order-transfer-fixture")))
    runner = root/"qs-early-square-runner/runner"
    directories = {arm:compiled/arm for arm in ARMS}
    directories["root_cache"] = root/"qs-family-roots/q9"
    pins = {"runner":sha(runner),"A4":sha(A4),"inputs":FIXTURE_SHA,"scheduler":sha(Path(__file__))}
    assert pins["runner"] == original["runner"] and pins["A4"] == original["A4"]
    for arm,directory in directories.items():
        for f in directory.glob("*.dylib"):
            key = arm+"/"+f.name
            pins[key] = sha(f)
            assert pins[key] == (original[key] if arm=="root_cache" else built["outputs"][arm])
        assert arm+"/retained.dylib" in pins
    (HERE/"pins.json").write_text(json.dumps(pins,sort_keys=True,indent=2)+"\n")
    return runner,directories


def write_table(path, rows):
    opener = gzip.open if path.suffix==".gz" else open
    with opener(path,"wt") as f:
        w=csv.DictWriter(f,rows[0].keys(),delimiter="\t",lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    runner,dirs = mounts()
    with (HERE/"inputs.tsv").open() as f:
        panel = list(csv.DictReader(f,delimiter="\t"))
    calls,blocks,receipts = [],[],[]
    cells = sorted({(int(r["bits"]),r["seed"]) for r in panel})
    for rotation in range(3):
        for bits,seed in cells:
            cell = [r for r in panel if int(r["bits"])==bits and r["seed"]==seed]
            warm = [r for r in cell if r["group"]=="warm"]
            cases = [r for r in cell if r["group"]=="balanced"]
            assert len(warm)==1 and len(cases)==3
            random.Random(f"transfer/case/{bits}/{seed}/{rotation}").shuffle(cases)
            rows = warm+cases
            names = list(dirs)
            random.Random(f"transfer/method/{bits}/{seed}/{rotation}").shuffle(names)
            for arm in names:
                b = dict(repeat=rotation,bits=bits,workers=1,arm=arm)
                rec = dispatch(runner,dirs[arm],b,rows,None)
                valid,bad = parse(b,rows,rec["lines"])
                assert rec["status"]=="0" and not bad and len(valid)==4,(arm,rec,bad)
                calls.extend(valid)
                receipts.append(dict(**b,seed=seed,**rec))
                blocks.append(dict(**b,seed=seed,**{k:v for k,v in rec.items() if k!="lines"},valid=len(valid)))
            print(f"rotation {rotation+1}, width {bits}, seed {seed} complete",flush=True)
            write_table(HERE/"calls.tsv.gz",calls)
            write_table(HERE/"blocks.tsv",blocks)
            with gzip.open(HERE/"receipts.jsonl.gz","wt") as f:
                for record in receipts:
                    f.write(json.dumps(record,separators=(",",":"))+"\n")
    assert len(calls)==360 and len(blocks)==90


if __name__ == "__main__":
    main()
