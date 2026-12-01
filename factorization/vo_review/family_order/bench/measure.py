"""Time source-pinned complete solvers on a fixed 14-number manifest."""
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
REF=HERE.parents[2]/"reference104"
sys.path.insert(0,str(REF/"early_square"))
from confirm import dispatch, parse

VO=("vo_stock","vo_q8","vo_q9","vo_q10","vo_q9_native")
OTHERS=("root_cache","msiqs","tifa","yama")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mounts():
    tmp=Path(os.environ.get("FAMILY_BUILDS","/private/tmp"))
    vo=Path(os.environ.get("FAMILY_VO",str(tmp/"family-order-known-panel")))
    directories={arm:vo/arm for arm in VO}
    directories.update(root_cache=tmp/"qs-family-roots/q9",msiqs=tmp/"qs-early-square/stock",
                       tifa=tmp/"qs-widersign-moment/balanced",yama=tmp/"qs-early-square-yama")
    runner=tmp/"qs-early-square-runner/runner"
    old=json.loads((REF/"family_yield/root_measure_pins.json").read_text())["sha256"]
    second=json.loads((REF/"early_square/confirm_pins.json").read_text())["hashes"]
    built=json.loads((HERE/"build.json").read_text())
    assert sha(runner)==old["runner"] and sha(HERE/"inputs.tsv")==built["panel"]
    hashes={"runner":sha(runner),"inputs":built["panel"],"A4":old["A4"]}
    from wider_sign.study import A4
    assert sha(A4)==old["A4"]
    for arm,directory in directories.items():
        for f in directory.glob("*.dylib"):
            digest=sha(f)
            if arm in VO: assert f.name=="retained.dylib" and digest==built["outputs"][arm]
            else:
                prior={"root_cache":"q9_rust","msiqs":"stock"}.get(arm,arm)+"/"+f.name
                assert digest==old.get(prior,second.get(prior)),(arm,f)
            hashes[arm+"/"+f.name]=digest
        assert arm+"/retained.dylib" in hashes
    return directories,runner,hashes


def write(name,rows):
    if not rows:return
    with (gzip.open(HERE/name,"wt") if name.endswith(".gz") else (HERE/name).open("w")) as f:
        w=csv.DictWriter(f, list(rows[0]),delimiter="\t",lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    dirs,runner,hashes=mounts()
    with (HERE/"inputs.tsv").open() as f:
        panel=list(csv.DictReader(f,delimiter="\t"))
    configs=[(a,1) for a in (*VO,*OTHERS)]+[(a,2) for a in OTHERS]
    seeds=sorted({r["seed"] for r in panel})
    raw=[];calls=[];blocks=[];failures=[]
    (HERE/"pins.json").write_text(json.dumps(hashes,sort_keys=True,indent=2)+"\n")
    for rep in range(3):
        for seed in seeds:
            selected=[r for r in panel if r["seed"]==seed]
            warm=[r for r in selected if r["group"]=="warm"]
            scored=[r for r in selected if r["group"]=="balanced"]
            assert len(warm)==1 and len(scored)==6
            random.Random(f"family-order/fixtures/{seed}/{rep}").shuffle(scored)
            rows=warm+scored
            choices=list(configs)
            random.Random(f"family-order/arms/{seed}/{rep}").shuffle(choices)
            for arm,cap in choices:
                b=dict(repeat=rep,bits=200,workers=cap,arm=arm)
                rec=dispatch(runner,dirs[arm],b,rows,None)
                out,bad=parse(b,rows,rec["lines"])
                for r in bad:r["seed"]=seed
                failures.extend(bad)
                calls.extend(out)
                raw.append(dict(**b,seed=seed,**rec))
                blocks.append(dict(**b,seed=seed,**{k:v for k,v in rec.items() if k!="lines"},
                                   valid=len(out),expected=len(rows)))
                if bad or rec["status"]!="0": print("FAIL",b,rec["diagnostic"],bad[:1],flush=True)
            print("Finished seed",seed,"rotation",rep+1,flush=True)
            write("calls.tsv.gz",calls)
            write("blocks.tsv",blocks)
            with gzip.open(HERE/"receipts.jsonl.gz","wt") as f:
                for r in raw:f.write(json.dumps(r,separators=(",",":"))+"\n")
            (HERE/"failures.json").write_text(json.dumps(failures,indent=2)+"\n")
    assert not failures and all(r["status"]=="0" for r in blocks)
    assert len(calls)==546 and sum(r["group"]=="balanced" for r in calls)==468


if __name__=="__main__":
    main()
