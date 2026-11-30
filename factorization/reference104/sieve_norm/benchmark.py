"""Measure complete factorizations and nested backend and A4 timings on the fixed panel."""
import argparse
import json
import os
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from panel import WIDTHS
from wider_sign.study import A4, EMPTY, REF, child, read, save, sha


def timed_block(runner, block, provider, mode, rows):
    env = dict(os.environ, PAIRPROOF_REFERENCES=str(provider), A4PAIR_LIB=str(A4),
               OMP_NUM_THREADS="1", TIFA_TUNING_DIR=str(EMPTY))
    lines, status, diagnostic, rss, busy = child([str(runner), mode], env, rows)
    observations = []
    if len(lines) > len(rows):
        raise ValueError((block, "extra output rows"))
    for line, row in zip(lines, rows):
        name, n, p, q, elapsed, cpu, pv, qv, factor, a4 = line.split()
        if (name != mode or [n, p, q] != [row["n_hex"], row["p_hex"], row["q_hex"]]
                or int(p, 16) * int(q, 16) != int(n, 16)
                or pv not in ("1", "2") or qv not in ("1", "2")
                or min(int(a4), int(factor)) <= 0 or int(a4) + int(factor) > int(elapsed)):
            raise ValueError((block, row, line))
        if row["group"] != "warm":
            observations.append(dict(**block, seed=row["seed"], n_hex=n, p_hex=p, q_hex=q,
                                     wall_ns=int(elapsed), cpu_ns=int(cpu), factor_ns=int(factor),
                                     a4_ns=int(a4), p_status=pv, q_status=qv))
    receipt = dict(**block, peak_rss_bytes=rss, host_busy_pct=busy, requested=len(rows),
                   returned=len(lines), status=status, diagnostic=diagnostic.strip() or "none")
    return observations, receipt


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scratch", type=Path)
    ap.add_argument("--runner", type=Path, default=Path("/private/tmp/qs-norm-runner/runner"))
    ap.add_argument("--geometry", type=Path, default=Path("/private/tmp/qs-norm-geometry"))
    ap.add_argument("--cache", type=Path, default=Path("/private/tmp/qs-norm-cache"))
    ap.add_argument("--tifa", type=Path, default=Path("/private/tmp/qs-widersign-moment/balanced"))
    args = ap.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    upstream = args.scratch / "upstream"
    upstream.mkdir(exist_ok=True)
    lib = upstream / "retained.dylib"
    upstream_binary = (REF / "msiqs.dylib").resolve(strict=True)
    if not lib.exists():
        lib.symlink_to(upstream_binary)
    if lib.resolve(strict=True) != upstream_binary:
        raise ValueError("different upstream library")
    arms = dict(quarter=args.cache/"stock", reuse=args.cache/"reuse", shape=args.geometry/"shape",
                flat=args.geometry/"flat", signed_tifa=args.tifa, upstream=upstream)
    pins = {p.resolve() for p in (HERE/"protocol.md", HERE/"inputs.tsv", Path(__file__),
                                  HERE/"panel.py", HERE/"analyze.py", args.runner, A4)}
    for directory in arms.values():
        pins.add((directory/"retained.dylib").resolve(strict=True))
        pins.update(p.resolve() for p in directory.glob("*.dylib"))
    freeze = args.scratch / "config.json"
    cfg = {str(p): sha(p) for p in sorted(pins)}
    if freeze.exists() and cfg != json.loads(freeze.read_text()):
        raise ValueError("configuration changed during the experiment")
    freeze.write_text(json.dumps(cfg, indent=2, sort_keys=True)+"\n")
    panel = read(HERE/"inputs.tsv")
    obs, blocks = [], []
    for rep in range(3):
        for wi, bits in enumerate(WIDTHS):
            selected = [r for r in panel if int(r["bits"]) == bits]
            cases = [r for r in selected if r["group"] != "warm"]
            random.Random(f"norm-input/{bits}/{rep}").shuffle(cases)
            warm = [r for r in selected if r["group"] == "warm"][rep % 2]
            for w in ((1, 2) if (rep+wi) % 2 == 0 else (2, 1)):
                variants = [(arm, f"retained{w}", path) for arm, path in arms.items()]
                if w == 1:
                    variants.append(("flint", "flint1", REF))
                random.Random(f"norm-order/{bits}/{w}/{rep}").shuffle(variants)
                for arm, mode, provider in variants:
                    dest = args.scratch / f"b-{rep}-{bits}-{w}-{arm}.json"
                    if not dest.exists():
                        block = dict(repeat=rep, bits=bits, workers=w, arm=arm)
                        rec = timed_block(args.runner, block, provider, mode, [warm]+cases)
                        tmp = dest.with_suffix(".tmp")
                        tmp.write_text(json.dumps(rec))
                        tmp.replace(dest)
                    observations, receipt = json.loads(dest.read_text())
                    blocks.append(receipt)
                    obs.extend(observations)
            print(f"Rotation {rep+1}/3, {bits} bits complete", flush=True)
    save(HERE/"calls.tsv.gz", list(obs[0]), obs)
    save(HERE/"blocks.tsv", list(blocks[0]), blocks)
    (HERE/"measurement-pins.json").write_text(freeze.read_text())
    if any(r["status"] != "0" or r["requested"] != r["returned"] for r in blocks):
        raise ValueError("incomplete measurements in blocks.tsv")


if __name__ == "__main__":
    main()
