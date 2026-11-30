"""Time the Rust implementation against three fixed controls on the frozen panel."""
import argparse
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from wider_sign.study import A4, measure, read, save, sha


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scratch", type=Path)
    ap.add_argument("--runner", type=Path, default=Path("/private/tmp/qs-widersign-runner/runner"))
    ap.add_argument("--a4", type=Path, default=A4)
    ap.add_argument("--rust", type=Path, default=Path("/private/tmp/qs-mainline-rust/quarter"))
    ap.add_argument("--native", type=Path, default=Path("/private/tmp/qs-mainline-moment"))
    ap.add_argument("--tifa", type=Path, default=Path("/private/tmp/qs-widersign-moment/balanced"))
    args = ap.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    arms = {"rust_quarter": args.rust, "main_quarter": args.native / "quarter",
            "main_stock": args.native / "stock", "tifa_quarter": args.tifa}
    files = [Path(__file__), HERE / "inputs.tsv", HERE / "rust_protocol.md", args.runner, args.a4]
    files.extend(d / "retained.dylib" for d in arms.values())
    pins = {str(p.resolve()): sha(p) for p in files}
    freeze = args.scratch / "pins.json"
    if freeze.exists() and json.loads(freeze.read_text()) != pins:
        raise ValueError("Changed Rust comparison inputs")
    freeze.write_text(json.dumps(pins, indent=2, sort_keys=True) + "\n")
    panel = read(HERE / "inputs.tsv")
    journal = []
    for rep in range(3):
        for wi, bits in enumerate((144, 168, 192)):
            group = [r for r in panel if int(r["bits"]) == bits]
            cases = [r for r in group if r["group"] != "warm"]
            random.Random(f"rust-mainline-input/{bits}/{rep}").shuffle(cases)
            warm = [r for r in group if r["group"] == "warm"][rep % 2]
            rows = [(warm, True)] + [(r, False) for r in cases]
            for workers in ((2, 1) if (rep + wi) % 2 == 0 else (1, 2)):
                order = list(arms)
                random.Random(f"rust-mainline-arm/{bits}/{workers}/{rep}").shuffle(order)
                for arm in order:
                    path = args.scratch / f"{rep}-{bits}-{workers}-{arm}.json"
                    if not path.exists():
                        block = dict(repeat=rep, bits=bits, workers=workers)
                        results = measure(args, block, arm, f"retained{workers}", arms[arm], rows)
                        tmp = path.with_suffix(".tmp")
                        tmp.write_text(json.dumps(results))
                        tmp.replace(path)
                    journal.append(json.loads(path.read_text()))
    for i, name in enumerate(("rust-calls.tsv.gz", "rust-failures.tsv", "rust-blocks.tsv")):
        rows = [r for entry in journal for r in entry[i]]
        columns = list(rows[0]) if rows else "repeat bits workers arm n_hex warm status detail".split()
        save(HERE / name, columns, rows)
    (HERE / "rust-measurement-pins.json").write_text(freeze.read_text())


if __name__ == "__main__":
    main()
