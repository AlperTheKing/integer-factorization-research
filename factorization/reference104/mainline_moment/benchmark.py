"""Run the predeclared end-to-end comparison with A4 v2 on both factors."""
import argparse
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from wider_sign.study import A4, REF, measure, read, save, sha


def variants(args, workers, upstream_mount):
    retained = f"retained{workers}"
    arms = [("main_" + mode, retained, args.main / mode)
            for mode in ("stock", "positive", "log", "quarter")]
    arms.extend([
        ("tifa_balanced", retained, args.tifa / "balanced/m0"),
        ("tifa_general", retained, args.tifa / "general/m0"),
        ("tifa_log", retained, args.tifa / "balanced/m3"),
        ("tifa_quarter", retained, args.tifa_moment),
        ("upstream", retained, upstream_mount),
        ("flint_qs", f"qsieve{workers}", args.references),
    ])
    if workers == 1:
        arms.extend([("pari", "parifactor1", args.references), ("msieve", retained, args.msieve)])
    return arms


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scratch", type=Path)
    ap.add_argument("--main", type=Path, default=Path("/private/tmp/qs-mainline-moment"))
    ap.add_argument("--runner", type=Path, default=Path("/private/tmp/qs-widersign-runner/runner"))
    ap.add_argument("--tifa", type=Path, default=Path("/private/tmp/qs-widersign"))
    ap.add_argument("--tifa-moment", type=Path, default=Path("/private/tmp/qs-widersign-moment/balanced"))
    ap.add_argument("--msieve", type=Path, default=Path("/private/tmp/qs-mainline-msieve"))
    ap.add_argument("--a4", type=Path, default=A4)
    ap.add_argument("--references", type=Path, default=REF)
    args = ap.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    # Use the public msiqs API with its requested worker count, in particular two
    # sieve workers plus the calling coordinator for the relaxed comparison.
    mount = args.scratch / "unmodified"
    mount.mkdir(exist_ok=True)
    target = (args.references / "msiqs.dylib").resolve(strict=True)
    link = mount / "retained.dylib"
    if not link.exists():
        link.symlink_to(target)
    if link.resolve() != target:
        raise ValueError("Unexpected msiqs reference mount")
    arms = {w: variants(args, w, mount) for w in (1, 2)}
    sources = [Path(__file__), HERE / "protocol.md", HERE / "inputs.tsv",
               HERE.parent / "wider_sign/study.py", args.runner, args.a4,
               args.runner.parent / "runner-build.json", args.main / "native-build.json"]
    sources.extend(d / "retained.dylib" for _, mode, d in arms[1] if mode == "retained1")
    freeze = args.scratch / "config.json"
    pins = {str(p.resolve()): sha(p) for p in sources}
    if freeze.exists() and json.loads(freeze.read_text()) != pins:
        raise ValueError("Sources, inputs or binaries changed since the first timing")
    freeze.write_text(json.dumps(pins, indent=2, sort_keys=True) + "\n")
    panel = read(HERE / "inputs.tsv")
    records = []
    for rep in range(3):
        for j, bits in enumerate((144, 168, 192)):
            group = [r for r in panel if int(r["bits"]) == bits]
            cases = [r for r in group if r["group"] != "warm"]
            random.Random(f"mainline-order/{bits}/{rep}").shuffle(cases)
            warm = [r for r in group if r["group"] == "warm"][rep % 2]
            rows = [(warm, True)] + [(r, False) for r in cases]
            for workers in ((1, 2) if (j + rep) % 2 == 0 else (2, 1)):
                order = arms[workers].copy()
                random.Random(f"mainline-arms/{bits}/{workers}/{rep}").shuffle(order)
                for arm, mode, provider in order:
                    key = args.scratch / f"{rep}-{bits}-{workers}-{arm}.json"
                    if not key.exists():
                        block = dict(repeat=rep, bits=bits, workers=workers)
                        record = measure(args, block, arm, mode, provider, rows)
                        tmp = key.with_suffix(".tmp")
                        tmp.write_text(json.dumps(record))
                        tmp.replace(key)
                    records.append(json.loads(key.read_text()))
            print(f"Rotation {rep+1}/3, {bits} bits complete", flush=True)
    for i, name in enumerate(("calls.tsv.gz", "failures.tsv", "blocks.tsv")):
        rows = [r for record in records for r in record[i]]
        columns = list(rows[0]) if rows else "repeat bits workers arm n_hex warm status detail".split()
        save(HERE / name, columns, rows)
    (HERE / "measurement-pins.json").write_text(freeze.read_text())


if __name__ == "__main__":
    main()
