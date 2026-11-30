"""Compare three complete-output single-number services across all six orders."""
import argparse
import csv
import hashlib
import io
import itertools
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("panel", "tifa", "out_prefix"):
        parser.add_argument(name, type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--controls", nargs=2, metavar=("CLASSIC", "TINY"), type=Path)
    group.add_argument("--rust", metavar="FACTOR104", type=Path)
    parser.add_argument("--rss-only", action="store_true", help="measure fresh process RSS separately")
    args = parser.parse_args()
    if hashlib.sha256(args.panel.read_bytes()).hexdigest() != (
        "97e815a1d33d31a598a565662ba4d9bc2d86e22ac727ee97c131651fb1a564b9"
    ):
        raise ValueError("expected the frozen 132-input replication panel")
    with args.panel.open() as data:
        panel = list(csv.DictReader(data, delimiter="\t"))
    labels = list(panel[0])
    if args.controls:
        classic, tiny = args.controls
        methods = {"classic": [classic.resolve(), "--once", "1"], "tiny": [tiny.resolve()],
                   "tifa": [args.tifa.resolve()]}
        schedule = itertools.permutations(methods)
    else:
        methods = {"rust": [args.rust.resolve(), "serial", "direct", "1", "0"],
                   "tifa": [args.tifa.resolve()]}
        schedule = [("rust", "tifa"), ("tifa", "rust")] * 2
    prefix = str(args.out_prefix)
    if args.rss_only:
        if sys.platform != "darwin" and not sys.platform.startswith("linux"):
            parser.error("RSS units are supported on Darwin and Linux")
        with (open(prefix + "-memory.tsv", "x") as out, args.panel.open("rb") as source,
              tempfile.TemporaryDirectory() as work):
            writer = csv.writer(out, delimiter="\t", lineterminator="\n")
            writer.writerow(["round", "order", "engine", "peak_rss_bytes"])
            env = dict(os.environ, OMP_NUM_THREADS="1", TIFA_TUNING_DIR=work)
            for rep, engines in enumerate(schedule):
                for slot, engine in enumerate(engines):
                    source.seek(0)
                    with subprocess.Popen(methods[engine], stdin=source, stdout=subprocess.DEVNULL,
                                          cwd=work, env=env) as child:
                        _, status, usage = os.wait4(child.pid, 0)
                        child.returncode = os.waitstatus_to_exitcode(status)
                        if child.returncode:
                            raise RuntimeError(f"{engine} failed its RSS verification run")
                        units = 1 if sys.platform == "darwin" else 1024
                        writer.writerow([rep, slot, engine, usage.ru_maxrss * units])
        return
    with (open(prefix + "-cases.tsv", "x") as cases, open(prefix + "-runs.tsv", "x") as runs,
          tempfile.TemporaryDirectory() as work):
        env = dict(os.environ, OMP_NUM_THREADS="1", TIFA_TUNING_DIR=work)
        case = csv.writer(cases, delimiter="\t", lineterminator="\n")
        run = csv.writer(runs, delimiter="\t", lineterminator="\n")
        case.writerow(["round", "order", "engine", "seq", *labels, "fallback", "wall_ns", "cpu_ns"])
        run.writerow(["round", "order", "engine", "verified", "fallbacks", "process_wall_ns"])
        for rep, engines in enumerate(schedule):
            order = panel[::-1] if rep % 2 else panel[:]
            shift = (rep * 47) % len(order)
            order = order[shift:] + order[:shift]
            data = io.StringIO()
            writer = csv.DictWriter(data, fieldnames=labels, delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(order)
            payload = data.getvalue().encode("ascii")
            for slot, engine in enumerate(engines):
                start = time.perf_counter_ns()
                proc = subprocess.run(methods[engine], input=payload, stdout=subprocess.PIPE,
                                      check=True, timeout=180, env=env, cwd=work)
                elapsed = time.perf_counter_ns() - start
                result = io.StringIO(proc.stdout.decode("ascii"))
                if engine == "rust" and not result.readline().startswith("wall_ns\t"):
                    raise ValueError("unexpected Rust service header")
                rows = list(csv.DictReader(result, delimiter="\t"))
                fallbacks = 0
                for i, (got, expected) in enumerate(zip(rows, order, strict=True)):
                    if engine == "rust":
                        if got["prefix"] != "0" or int(got["trial"]) > int(got["brent"]):
                            raise ValueError("inconsistent Rust route")
                        got.update(method="rust", fallback=got["brent"], wall_ns=got["job_ns"], cpu_ns="-")
                    if got["method"] != engine or any(got[k] != expected[k] for k in labels):
                        raise ValueError(f"output mismatch for {engine} row {i}")
                    fallback = int(got["fallback"])
                    if fallback not in (0, 1) or int(got["wall_ns"]) <= 0:
                        raise ValueError("invalid diagnostic")
                    fallbacks += fallback
                    case.writerow([rep, slot, engine, i, *(got[k] for k in labels),
                                   fallback, got["wall_ns"], got["cpu_ns"]])
                run.writerow([rep, slot, engine, len(rows), fallbacks, elapsed])
                runs.flush()
                cases.flush()


if __name__ == "__main__":
    main()
