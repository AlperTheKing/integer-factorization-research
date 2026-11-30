"""Measure the prospective moment selector and independent Rust references."""
import argparse
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from wider_sign.study import A4, REF, measure, read, save, sha


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scratch", type=Path)
    ap.add_argument("--providers", type=Path, default=Path("/private/tmp/qs-widersign"))
    ap.add_argument("--moment", type=Path, default=Path("/private/tmp/qs-widersign-moment/balanced"))
    ap.add_argument("--yama", type=Path, default=Path("/private/tmp/qs-widersign-extra"))
    ap.add_argument("--runner", type=Path, default=Path("/private/tmp/qs-widersign-runner/runner"))
    ap.add_argument("--a4", type=Path, default=A4)
    ap.add_argument("--references", type=Path, default=REF)
    args = ap.parse_args()
    panel = read(HERE/"moment-inputs.tsv")
    args.scratch.mkdir(exist_ok=True, parents=True)
    variants = [("balanced0", args.providers/"balanced/m0"), ("balanced3", args.providers/"balanced/m3"),
                ("moment", args.moment), ("msiqs", args.references),
                ("yama_siqs", args.yama), ("yama_auto", args.yama/"auto")]
    paths = [Path(__file__), HERE/"study.py", HERE/"moment_protocol.md", HERE/"moment-inputs.tsv",
             args.runner, args.a4, args.runner.parent/"runner-build.json"]
    paths += [d/("msiqs.dylib" if arm=="msiqs" else "retained.dylib") for arm,d in variants]
    pin = json.dumps({str(p.resolve()):sha(p) for p in paths}, indent=2)+"\n"
    freeze = args.scratch/"config.json"
    if freeze.exists() and freeze.read_text()!=pin:
        raise ValueError("source or executable changed since freeze")
    freeze.write_text(pin)
    records = []
    for rep in range(3):
        for j, bits in enumerate((132,160,192)):
            cases=[r for r in panel if int(r["bits"])==bits and r["group"]!="warm"]
            rng=random.Random(f"moment-order/{bits}/{rep}")
            rng.shuffle(cases)
            warm=[r for r in panel if int(r["bits"])==bits and r["group"]=="warm"][rep%2]
            rows=[(warm,True)]+[(r,False) for r in cases]
            for w in ((1,2) if (rep+j)%2==0 else (2,1)):
                offset=(j+2*rep)%len(variants)
                for arm,d in variants[offset:]+variants[:offset]:
                    mode=("msiqs" if arm=="msiqs" else "retained")+str(w)
                    path=args.scratch/f"{rep}-{bits}-{w}-{arm}.json"
                    if not path.exists():
                        rec=measure(args,dict(repeat=rep,bits=bits,workers=w),arm,mode,d,rows)
                        tmp=path.with_suffix(".tmp")
                        tmp.write_text(json.dumps(rec))
                        tmp.replace(path)
                    records.append(json.loads(path.read_text()))
            print(f"rotation {rep+1}/3, {bits} bits complete",flush=True)
    for i, name in enumerate(("calls.tsv.gz","failures.tsv","blocks.tsv")):
        rows=[r for rec in records for r in rec[i]]
        fields=list(rows[0]) if rows else "repeat bits workers arm n_hex warm status detail".split()
        save(HERE/("moment-"+name), fields, rows)
    (HERE/"moment-measurement-pins.json").write_text(pin)


if __name__=="__main__":
    main()
