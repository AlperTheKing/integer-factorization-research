"""Measure complete one- and two-worker calls on the pinned transfer manifest."""
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
TRANSFER=HERE.parents[1]/"family_order/transfer"
sys.path.insert(0,str(HERE.parents[2]/"reference104/early_square"))
from confirm import dispatch,parse
from wider_sign.study import A4

CONFIGS=(("native_q8",1),("scalar_q8",1),("pipeline_native",1),("pipeline_native",2),
         ("pipeline_scalar",1),("pipeline_scalar",2),("root_cache",1),("root_cache",2),("msiqs",1),("msiqs",2))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mounts():
    tmp=Path(os.environ.get("FAMILY_BUILDS","/private/tmp"))
    prev=Path(os.environ.get("FAMILY_TRANSFER_BUILD",str(tmp/"family-order-transfer-fixture")))
    new=Path(os.environ.get("FAMILY_WORKERS_BUILD",str(tmp/"vo-family-workers-01")))
    runner=tmp/"qs-early-square-runner/runner"
    dirs={"native_q8":prev/"native_q8","scalar_q8":prev/"scalar_q8",
          "pipeline_native":new/"native","pipeline_scalar":new/"scalar","root_cache":tmp/"qs-family-roots/q9","msiqs":tmp/"qs-early-square/stock"}
    prior=json.loads((TRANSFER/"pins.json").read_text())
    prior.update({k:v for k,v in json.loads((TRANSFER.parent/"bench/pins.json").read_text()).items() if k.startswith("msiqs/")})
    current=json.loads((HERE/"build.json").read_text())
    assert current["inputs"]==prior["inputs"]
    paths={"inputs":TRANSFER/"inputs.tsv","runner":runner,"A4":A4}
    pins={k:sha(f) for k,f in paths.items()}
    assert all(prior[k]==v for k,v in pins.items())
    for arm,d in dirs.items():
        assert (d/"retained.dylib").is_file()
        for f in d.glob("*.dylib"):
            key=f"{arm}/{f.name}"
            pins[key]=sha(f)
            want=current["builds"][arm.split("_",1)[1]] if arm.startswith("pipeline_") else prior[key]
            assert pins[key]==want,(arm,f,pins[key],want)
    pins["scheduler"]=sha(Path(__file__))
    pins["protocol"]=sha(HERE.parent/"protocol.md")
    return runner,dirs,pins


def save(name,rows):
    path=HERE/name
    opener=gzip.open if path.suffix==".gz" else open
    with opener(path,"wt") as f:
        writer=csv.DictWriter(f,list(rows[0]),delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    runner,dirs,pins=mounts()
    (HERE/"timing_pins.json").write_text(json.dumps(pins,indent=2,sort_keys=True)+"\n")
    if sys.argv[1:]==["--verify-pins"]: return
    assert not sys.argv[1:]
    with (TRANSFER/"inputs.tsv").open() as f: panel=list(csv.DictReader(f,delimiter="\t"))
    calls,blocks,raw,failures=[],[],[],[]
    for rep in range(3):
        for bits,seed in sorted({(int(r["bits"]),r["seed"]) for r in panel}):
            cell=[r for r in panel if r["seed"]==seed and int(r["bits"])==bits]
            warm=[r for r in cell if r["group"]=="warm"]
            cases=[r for r in cell if r["group"]=="balanced"]
            assert len(warm)==1 and len(cases)==3
            random.Random(f"family-worker-fixtures/{rep}/{bits}/{seed}").shuffle(cases)
            rows=warm+cases
            arms=list(CONFIGS)
            random.Random(f"family-worker-arms/{rep}/{bits}/{seed}").shuffle(arms)
            for arm,cap in arms:
                b=dict(repeat=rep,bits=bits,arm=arm,workers=cap)
                rec=dispatch(runner,dirs[arm],b,rows,None)
                obs,bad=parse(b,rows,rec["lines"])
                calls.extend(obs)
                failures.extend(dict(**r,seed=seed) if "seed" not in r else r for r in bad)
                raw.append(dict(**b,seed=seed,**rec))
                blocks.append(dict(**b,seed=seed,valid=len(obs),expected=len(rows),
                                   **{k:v for k,v in rec.items() if k!="lines"}))
                if bad or rec["status"]!="0":print("Failure",b,bad,rec["diagnostic"],flush=True)
            print(f"Rotation {rep+1}, width {bits}, seed {seed}: {len(blocks)}/180 blocks",flush=True)
            if calls:save("calls.tsv.gz",calls)
            save("blocks.tsv",blocks)
            with gzip.open(HERE/"receipts.jsonl.gz","wt") as f:
                for r in raw:f.write(json.dumps(r,separators=(",",":"))+"\n")
            (HERE/"failures.json").write_text(json.dumps(failures,indent=2)+"\n")
    assert len(calls)==720 and len(blocks)==180 and not failures
    assert all(r["status"]=="0" and r["valid"]==4 for r in blocks)


if __name__=="__main__":main()
