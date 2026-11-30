"""Benchmark complete, A4-verified factorizations using independent per-block journals."""
import argparse
import json
import os
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from wider_sign.study import A4, REF, measure, read, save, sha


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scratch", type=Path)
    ap.add_argument("--router", type=Path, default=Path("/private/tmp/qs-wide-hybrid"))
    ap.add_argument("--prefix", type=Path, default=Path("/private/tmp/qs-wide-prefix/prelude.dylib"))
    ap.add_argument("--cado", type=Path, default=Path("/private/tmp/qs-wide-cado/prelude.dylib"))
    ap.add_argument("--a4", type=Path, default=A4)
    ap.add_argument("--runner", type=Path, default=Path("/private/tmp/qs-widersign-runner/runner"))
    ap.add_argument("--general", type=Path, default=Path("/private/tmp/qs-widersign/general/m0"))
    ap.add_argument("--tifa", type=Path, default=Path("/private/tmp/qs-widersign-moment/balanced"))
    ap.add_argument("--mainline", type=Path, default=Path("/private/tmp/qs-mainline-rust/quarter"))
    ap.add_argument("--references", type=Path, default=REF)
    args = ap.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    upstream = args.scratch / "upstream"
    upstream.mkdir(exist_ok=True)
    library = upstream / "retained.dylib"
    expected = (args.references / "msiqs.dylib").resolve(strict=True)
    if not library.exists():
        library.symlink_to(expected)
    assert library.resolve() == expected
    modes = {k: args.router/k for k in ("none", "pm1", "one", "full", "cado_fixed", "cado")}
    modes.update(general_tifa=args.general, signed_tifa=args.tifa, signed_main=args.mainline)
    for name, path in [("WIDE_HYBRID_TIFA", args.tifa/"retained.dylib"),
                       ("WIDE_HYBRID_MAIN", args.mainline/"retained.dylib"),
                       ("WIDE_HYBRID_PREFIX", args.prefix), ("WIDE_HYBRID_CADO", args.cado)]:
        os.environ[name] = str(path.resolve(strict=True))
    sources = [Path(__file__), HERE/"protocol.md", HERE/"inputs.tsv",
               HERE.parent/"wider_sign/study.py", args.runner, args.runner.parent/"runner-build.json",
               args.a4, args.prefix, args.cado, expected, *(d/"retained.dylib" for d in modes.values())]
    pins = {str(p.resolve()): sha(p) for p in sources}
    freeze = args.scratch/"config.json"
    if freeze.exists() and json.loads(freeze.read_text()) != pins:
        raise ValueError("Configuration changed after timing started")
    freeze.write_text(json.dumps(pins, sort_keys=True, indent=2)+"\n")
    panel = read(HERE/"inputs.tsv")
    journal = []
    for rep in range(3):
        for wi, bits in enumerate((144,168,192)):
            group = [r for r in panel if int(r["bits"]) == bits]
            cases = [r for r in group if r["group"] != "warm"]
            random.Random(f"wide-prefix-cases/{rep}/{bits}").shuffle(cases)
            warm = [r for r in group if r["group"] == "warm"][rep%2]
            rows = [(warm,True)] + [(r,False) for r in cases]
            for w in ((1,2) if (rep+wi)%2 == 0 else (2,1)):
                arms = [(name, f"retained{w}", d) for name,d in modes.items()]
                if w == 1:
                    arms.extend([("flint","flint1",args.references),("pari","parifactor1",args.references)])
                else:
                    arms.append(("stock_extra","retained2",upstream))
                random.Random(f"wide-prefix-arms/{rep}/{bits}/{w}").shuffle(arms)
                for arm,mode,provider in arms:
                    path = args.scratch/f"{rep}-{bits}-{w}-{arm}.json"
                    if not path.exists():
                        block = dict(repeat=rep, bits=bits, workers=w)
                        rec = measure(args,block,arm,mode,provider,rows)
                        tmp = path.with_suffix(".tmp")
                        tmp.write_text(json.dumps(rec))
                        tmp.replace(path)
                    journal.append(json.loads(path.read_text()))
            print(f"Rotation {rep+1}/3: {bits} bits complete",flush=True)
    for i,name in enumerate(("calls.tsv.gz","failures.tsv","blocks.tsv")):
        data = [r for record in journal for r in record[i]]
        columns = list(data[0]) if data else "repeat bits workers arm n_hex warm status detail".split()
        save(HERE/name,columns,data)
    (HERE/"measurement-pins.json").write_text(freeze.read_text())


if __name__ == "__main__":
    main()
