"""Benchmark GMP-width services with identical endpoints and resumable measurement blocks."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import random
import signal
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dyadic_family"))
from measure import A4, EMPTY, REF, cpu_ticks, machine_busy, read, save


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def methods(args, workers):
    w = str(workers)
    arms = [(hint + str(i), "retained"+w, args.providers/hint/f"m{i}")
            for hint in ("balanced", "general") for i in ((0, 1, 3) if hint == "balanced" else (0, 3))]
    for name in ("stock", "msiqs", "flint", "qsieve"):
        arms.append((name, name+w, args.references))
    if workers == 1:
        arms.append(("pari", "parifactor1", args.references))
    return arms


def child(command, env, rows):
    """Read the individual child's peak RSS, retaining output if a later row fails."""
    with tempfile.TemporaryFile() as src, tempfile.TemporaryFile() as dest, tempfile.TemporaryFile() as err:
        src.write("".join(r["n_hex"]+"\n" for r in rows).encode())
        src.seek(0)
        actions = [(os.POSIX_SPAWN_DUP2, f.fileno(), i) for i, f in enumerate((src, dest, err))]
        ticks = cpu_ticks()
        pid = os.posix_spawn(command[0], command, env, file_actions=actions)
        deadline = time.monotonic() + 90
        timed_out = False
        while True:
            got, status, usage = os.wait4(pid, os.WNOHANG)
            if got:
                break
            if time.monotonic() >= deadline:
                os.kill(pid, signal.SIGKILL)
                _, status, usage = os.wait4(pid, 0)
                timed_out = True
                break
            time.sleep(0.005)
        load = machine_busy(ticks, cpu_ticks())
        dest.seek(0)
        err.seek(0)
        return (dest.read().decode().splitlines(), "timeout" if timed_out else str(os.waitstatus_to_exitcode(status)),
                err.read().decode(errors="replace")[-300:].strip(), int(usage.ru_maxrss)*(1 if sys.platform=="darwin" else 1024), load)


def measure(args, block, arm, mode, provider, rows, retry=False):
    seq = [(row, is_warm) for row, is_warm in rows]
    env = {**os.environ, "PAIRPROOF_REFERENCES": str(provider), "A4PAIR_LIB": str(args.a4),
           "OMP_NUM_THREADS": "1", "TIFA_TUNING_DIR": str(EMPTY)}
    lines, status, diagnostic, peak, busy = child([str(args.runner), mode], env, [r for r, _ in seq])
    if len(lines) > len(seq):
        raise RuntimeError((mode, "excess result rows", lines[-1]))
    observations = []
    failures = []
    for line, (row, warm) in zip(lines, seq):
        name, n, p, q, wall, cpu, pv, qv = line.split()
        if ([name, n, p, q] != [mode, row["n_hex"], row["p_hex"], row["q_hex"]]
            or int(p,16)*int(q,16) != int(n,16) or pv not in ("1", "2") or qv not in ("1", "2")):
            raise ValueError((block, arm, row, line))
        if not warm:
            observations.append(dict(**block, arm=arm, seed=row["seed"], group=row["group"], n_hex=n,
                                     p_hex=p, q_hex=q, wall_ns=int(wall), cpu_ns=int(cpu), p_status=pv, q_status=qv))
    receipts = [dict(**block, arm=arm, requested=len(seq), returned=len(lines), peak_rss_bytes=peak,
                     busy_pct=busy, status=status, retry=int(retry))]
    if status == "0" and len(lines) == len(seq):
        return observations, failures, receipts
    if retry:
        for row, warm in seq[len(lines):]:
            failures.append(dict(**block, arm=arm, n_hex=row["n_hex"], warm=int(warm),
                                 status=status, detail=diagnostic.replace("\n", " ")))
    else:
        for item in seq[len(lines):]:
            obs, errs, rec = measure(args, block, arm, mode, provider, [item], retry=True)
            observations.extend(obs)
            failures.extend(errs)
            receipts.extend(rec)
    return observations, failures, receipts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("work", type=Path, help="resumable scratch directory")
    parser.add_argument("--runner", type=Path, default=Path("/private/tmp/qs-widersign-runner/runner"))
    parser.add_argument("--providers", type=Path, default=Path("/private/tmp/qs-widersign"))
    parser.add_argument("--references", type=Path, default=REF)
    parser.add_argument("--a4", type=Path, default=A4)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    args.work.mkdir(parents=True, exist_ok=True)
    inputs = read(HERE / "inputs.tsv")
    widths = sorted({int(r["bits"]) for r in inputs})
    arms = {w: methods(args, w) for w in (1,2)}
    pin_files = {Path(__file__).resolve(), HERE/"protocol.md", HERE/"inputs.tsv", args.runner, args.a4,
                 args.references/"stock.dylib", args.references/"msiqs.dylib"}
    pin_files.update(provider/"retained.dylib" for _, mode, provider in arms[1] if mode=="retained1")
    pin_files.update(p for p in (args.runner.parent/"build.json", args.runner.parent/"pari.dylib") if p.exists())
    config = {str(p):sha(p) for p in sorted(pin_files)}
    freeze = args.work/"config.json"
    if freeze.exists() and json.loads(freeze.read_text()) != config:
        raise ValueError("different binaries, sources or inputs in existing measurement directory")
    freeze.write_text(json.dumps(config, indent=2)+"\n")
    finished = []
    for rep in range(3):
        for j, bits in enumerate(widths):
            cases = [r for r in inputs if int(r["bits"])==bits and r["group"]!="warm"]
            random.Random(f"wide-rows/{bits}/{rep}").shuffle(cases)
            warm = [r for r in inputs if int(r["bits"])==bits and r["group"]=="warm"][rep%2]
            rows = [(warm, True)] + [(r, False) for r in cases]
            for w in ((1,2) if (rep+j)%2==0 else (2,1)):
                variants = arms[w]
                offset = (j+3*rep)%len(variants)
                for arm, mode, provider in variants[offset:]+variants[:offset]:
                    key = f"{rep}-{bits}-{w}-{arm}"
                    result = args.work/(key+".json")
                    if not result.exists():
                        block = dict(repeat=rep, bits=bits, workers=w)
                        record = measure(args, block, arm, mode, provider, rows)
                        tmp = result.with_suffix(".tmp")
                        tmp.write_text(json.dumps(record))
                        tmp.replace(result)
                    finished.append(result)
            print(f"repeat {rep+1}/3, {bits} bits: both worker budgets complete", flush=True)
    results = [json.loads(p.read_text()) for p in finished]
    for i, name in enumerate(("calls.tsv.gz","failures.tsv","blocks.tsv")):
        rows = [row for triple in results for row in triple[i]]
        fields = list(rows[0]) if rows else "repeat bits workers arm n_hex warm status detail".split()
        save(args.out/name, fields, rows)
    (args.out/"measurement-pins.json").write_text(freeze.read_text())


if __name__ == "__main__":
    main()
