"""Block-rotated single-thread comparisons and process peak RSS on macOS."""
import argparse
from collections import defaultdict
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile

from solver_study import read, write

# Keep the candidate's completion identical to the retained TIFA control.
ENGINES = [
    ("row_divisors", "combined", 3),
    ("retained_tifa", "combined", 0),
    ("stock_tifa", "stock", 0),
    ("mainline_msiqs", "mainline", 0),
    ("embedded_msiqs", "embedded", 0),
]


def run(directory, lib, arm, cases, grid):
    args = [directory/"runner", lib]
    env = dict(os.environ, OMP_NUM_THREADS="1", TIFA_TUNING_DIR=str(grid.parent))
    warm = cases[:4]
    with tempfile.TemporaryFile() as source, tempfile.TemporaryFile() as target:
        source.write("".join(f"{arm} {r['n_hex']}\n" for r in warm + cases).encode())
        source.seek(0)
        proc = subprocess.Popen(args, stdin=source, stdout=target, stderr=subprocess.PIPE, env=env)
        _, status, usage = os.wait4(proc.pid, 0)
        proc.returncode = os.waitstatus_to_exitcode(status)
        error = proc.stderr.read()
        proc.stderr.close()
        if proc.returncode or error:
            raise RuntimeError((proc.returncode,error))
        target.seek(0)
        rows = []
        for i,(r,line) in enumerate(zip(warm + cases, target, strict=True)):
            mode, n, p, q, ns, *_ = line.decode().split()
            assert arm == int(mode) and (n,p,q) == tuple(r[k] for k in ("n_hex","p_hex","q_hex"))
            if i >= len(warm):
                rows.append((n, int(ns)))
    return rows, usage.ru_maxrss


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for k in ("library","grid","study"):
        ap.add_argument(k,type=Path)
    args = ap.parse_args()
    cases = read(args.study/"divisor-inputs.tsv")
    records, rss = [], []
    groups = defaultdict(list)
    for rep in range(len(ENGINES)):
        shuffled = random.Random(521837 + rep).sample(cases, len(cases))
        engines = ENGINES[rep:] + ENGINES[:rep]
        for name, library, arm in engines:
            data, peak = run(args.study, args.library/(library+".dylib"), arm, shuffled, args.grid)
            rss.append(dict(rep=rep, engine=name, peak_bytes=peak))
            for n,ns in data:
                records.append(dict(rep=rep, engine=name, n_hex=n, wall_ns=ns))
                groups[name,n].append(ns)
    summary = []
    for name,_,_ in ENGINES:
        samples = [statistics.median(groups[name,r["n_hex"]]) for r in cases]
        mem = [r["peak_bytes"] for r in rss if r["engine"] == name]
        summary.append(dict(engine=name, inputs=len(samples), mean_us=round(statistics.mean(samples)/1000,3),
                            median_peak_bytes=statistics.median(mem)))
    write(args.study/"divisor-ref-calls.tsv.gz", records)
    write(args.study/"divisor-ref-rss.tsv", rss)
    write(args.study/"divisor-ref-summary.tsv", summary)


if __name__ == "__main__":
    main()
