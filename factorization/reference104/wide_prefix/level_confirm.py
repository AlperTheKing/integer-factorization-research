"""Confirm the frozen ECM schedule with complete A4-verified requests on fresh inputs."""
import argparse
import json
import os
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from wider_sign.study import A4,measure,read,save,sha


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scratch",type=Path)
    ap.add_argument("--runner",type=Path,default=Path("/private/tmp/qs-widersign-runner/runner"))
    ap.add_argument("--a4",type=Path,default=A4)
    ap.add_argument("--learned",type=Path,default=Path("/private/tmp/qs-wide-learned"))
    ap.add_argument("--hybrid",type=Path,default=Path("/private/tmp/qs-wide-hybrid"))
    args=ap.parse_args()
    args.scratch.mkdir(parents=True,exist_ok=True)
    levels=Path("/private/tmp/qs-wide-levels/levels.dylib")
    native=Path("/private/tmp/qs-wide-prefix/prelude.dylib")
    arms={"trained":args.learned/"trained","natural":args.learned/"natural",
          "full":args.hybrid/"full","none":args.hybrid/"none",
          "general_tifa":Path("/private/tmp/qs-widersign/general/m0"),
          "signed_tifa":Path("/private/tmp/qs-widersign-moment/balanced"),
          "signed_main":Path("/private/tmp/qs-mainline-rust/quarter")}
    policy=HERE/"level_policy.tsv"
    fit=json.loads((HERE/"level_policy_freeze.json").read_text())
    assert fit["policy"]==sha(policy) and fit["ledger"]==sha(HERE/"level_training_calls.tsv.gz")
    for key,value in [("LEARNED_ROUTER_POLICY",policy),("LEARNED_ROUTER_LEVELS",levels),
                      ("WIDE_HYBRID_PREFIX",native),("WIDE_HYBRID_TIFA",arms["signed_tifa"]/"retained.dylib"),
                      ("WIDE_HYBRID_MAIN",arms["signed_main"]/"retained.dylib")]:
        os.environ[key]=str(value.resolve(strict=True))
    files=[Path(__file__),args.runner,args.a4,levels,native,policy,HERE/"level_protocol.md",
           HERE/"level_confirmation_inputs.tsv",HERE/"level_policy_freeze.json",*(v/"retained.dylib" for v in arms.values())]
    pins={str(p.resolve()):sha(p) for p in files}
    config=args.scratch/"sources.json"
    if config.exists() and json.loads(config.read_text())!=pins:
        raise ValueError("Confirmation configuration changed")
    config.write_text(json.dumps(pins,sort_keys=True,indent=2)+"\n")
    panel=read(HERE/"level_confirmation_inputs.tsv")
    train={r["n_hex"] for r in read(HERE/"level_training_inputs.tsv")}
    assert not train.intersection(r["n_hex"] for r in panel)
    records=[]
    for rep in range(3):
        for wi,bits in enumerate((144,168,192)):
            group=[r for r in panel if int(r["bits"])==bits]
            cases=[r for r in group if r["group"]!="warm"]
            random.Random(f"level-input/{rep}/{bits}").shuffle(cases)
            warm=[r for r in group if r["group"]=="warm"][rep%2]
            rows=[(warm,True)]+[(r,False) for r in cases]
            for cap in ((1,2) if (rep+wi)%2==0 else (2,1)):
                order=list(arms)
                random.Random(f"level-arm/{rep}/{bits}/{cap}").shuffle(order)
                for name in order:
                    file=args.scratch/f"{rep}-{bits}-{cap}-{name}.json"
                    if not file.exists():
                        block=dict(repeat=rep,bits=bits,workers=cap)
                        result=measure(args,block,name,f"retained{cap}",arms[name],rows)
                        tmp=file.with_suffix(".tmp")
                        tmp.write_text(json.dumps(result))
                        tmp.replace(file)
                    records.append(json.loads(file.read_text()))
            print(f"Confirmation {rep+1}/3 at {bits} bits complete",flush=True)
    for i,name in enumerate(("level_calls.tsv.gz","level_failures.tsv","level_blocks.tsv")):
        rows=[r for rec in records for r in rec[i]]
        keys=list(rows[0]) if rows else "repeat bits workers arm n_hex warm status detail".split()
        save(HERE/name,keys,rows)
    (HERE/"level_measurement_pins.json").write_text(config.read_text())


if __name__=="__main__":
    main()
