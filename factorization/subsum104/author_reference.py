"""Run the original Hittmeir SSS on a frozen nine-input synthetic subset.

Use the unmodified repository at the pinned commit and an isolated interpreter
with sympy==1.12, gmpy2==2.2.1, mpmath==1.3.0. Run this file under that
interpreter with CHECKOUT, OUTPUT.tsv and OUTPUT.json.gz as its arguments.
"""
import csv
from datetime import datetime, timezone
import gzip
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import random
import re
import signal
import statistics
import subprocess
import sys
import time

PIN = "8dbaf6d39ab88a40380965d25ec2c363d7f27358"
RESULTS = Path(__file__).resolve().parents[1] / "results"
IDS = {104341: [6, 7, 10], 104347: [8, 10, 19], 104359: [2, 7, 10]}
PACKAGES = {"sympy": "1.12", "gmpy2": "2.2.1", "mpmath": "1.3.0"}
DEADLINE = 30
MARK = "__AUTHOR_SSS_TIMING__"


def clean(checkout):
    git = ["git", "-C", str(checkout)]
    if subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() != PIN:
        raise ValueError("incorrect source revision")
    if subprocess.check_output(git + ["status", "--porcelain", "--untracked-files=all"], text=True):
        raise ValueError("the upstream checkout must be clean")


def select():
    certified = {}
    with (RESULTS / "subsum104-profile.tsv").open() as f:
        for line in f:
            if not line.startswith("# certified\t"):
                continue
            _, seed, panel, idx, n, pairs = line.rstrip().split("\t")
            if panel == "two-prime":
                certified[int(seed), int(idx)] = (n, sorted(int(p) for token in pairs.split(",")
                                                            for p, e in [token.split("^")] for _ in range(int(e))))
    grouped = {seed: [] for seed in IDS}
    with (RESULTS / "subsum104-single.tsv").open() as f:
        for r in csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"):
            if r["panel"] != "two-prime" or r["method"] != "direct-KMPQS":
                continue
            seed, idx = int(r["seed"]), int(r["input_id"])
            n = int(r["n_hex"], 16)
            if seed not in IDS or not 30 <= len(str(n)) <= 32 or len(grouped[seed]) == 3:
                continue
            known_n, factors = certified[seed, idx]
            if known_n != r["n_hex"] or len(factors) != 2 or factors[0] * factors[1] != n:
                raise ValueError("invalid independent certificate input")
            median = lambda k: statistics.median(map(int, r[k].split(",")))
            grouped[seed].append((idx, n, factors, median("wall_ns"), median("cpu_ns")))
    if any([a[0] for a in rows] != IDS[seed] for seed, rows in grouped.items()):
        raise ValueError("frozen sample selection changed")
    return [(s, *row) for s, rows in grouped.items() for row in rows]


class Deadline(BaseException):
    pass


def worker(checkout, n):
    sys.path.insert(0, str(checkout / "sssif"))
    import sss
    def stop(*unused):
        raise Deadline()
    signal.signal(signal.SIGALRM, stop)
    random.seed(1)
    signal.setitimer(signal.ITIMER_REAL, DEADLINE)
    wall, cpu = time.monotonic_ns(), time.process_time_ns()
    status, detail = "returned", ""
    try:
        sss.SSS(n)
    except Deadline:
        status = "timeout"
    except SystemExit as exc:
        status, detail = "system_exit", str(exc)
    except Exception as exc:
        status, detail = "error", repr(exc)
    finally:
        elapsed_cpu, elapsed_wall = time.process_time_ns() - cpu, time.monotonic_ns() - wall
        signal.setitimer(signal.ITIMER_REAL, 0)
    info = dict(call_status=status, detail=detail, wall_ns=elapsed_wall, cpu_ns=elapsed_cpu)
    print(MARK + json.dumps(info), file=sys.stderr)


def run(checkout, output, transcript):
    checkout = checkout.resolve()
    clean(checkout)
    if any(version(p) != v for p, v in PACKAGES.items()):
        raise ValueError(f"expected dependency versions {PACKAGES}")
    samples = select()
    stdout_log = []
    fields = ("seed", "input_id", "digits", "n_hex", "p", "q", "status", "reported_factors",
              "author_wall_ns", "author_process_ns", "native_direct_wall_ns", "native_direct_thread_ns")
    with output.open("w") as target:
        print(f"# upstream=sbaresearch/smoothsubsumsearch revision={PIN} entry=sssif/sss.py:SSS", file=target)
        print(f"# Python={platform.python_version()} packages={json.dumps(PACKAGES,sort_keys=True)} host={platform.platform()}", file=target)
        print("# first three qualifying two-prime records per seed at 30..32 decimal digits, file order; every outcome retained", file=target)
        print("# one fresh process and call per number; imports excluded, no factoring warm-up, default upstream prime-base construction included", file=target)
        print("# seed=1 hashseed=0 wall deadline 30s; author monotonic/process time; native matched historical full direct-KMPQS six-sample median wall/thread time", file=target)
        print("# PARI-certified prime labels supplied to result checking only; timings are implementation-specific", file=target)
        writer = csv.DictWriter(target, fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for seed, idx, n, factors, wall, cpu in samples:
            started = datetime.now(timezone.utc).isoformat()
            env = dict(os.environ, PYTHONHASHSEED="0", PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
            argv = [sys.executable, "-B", "-u", str(Path(__file__).resolve()), "--worker", str(checkout), str(n)]
            try:
                child = subprocess.run(argv, env=env, capture_output=True, timeout=DEADLINE + 10)
                out, err = child.stdout.decode(), child.stderr.decode()
                marker = [l for l in err.splitlines() if l.startswith(MARK)]
                info = json.loads(marker[0][len(MARK):]) if len(marker) == 1 else dict(call_status="worker_error")
                if child.returncode:
                    info["call_status"] = "worker_error"
            except subprocess.TimeoutExpired as exc:
                out, err = (exc.stdout or b"").decode(), (exc.stderr or b"").decode()
                info = dict(call_status="hard_timeout")
            messages = out + "\n" + info.get("detail", "")
            reported = re.findall(r"Proper factors found:\s*(\d+)\s*\|\s*(\d+)", messages)
            status = info["call_status"]
            if status in ("returned", "system_exit"):
                if not reported:
                    status = "no_factor"
                elif len(reported) == 1 and sorted(map(int, reported[0])) == factors:
                    status = "certified"
                else:
                    status = "wrong_factors"
            stdout_log.append(dict(seed=seed, input_id=idx, n_hex=f"{n:x}", started_utc=started,
                                   stdout=out, stderr=err, **info))
            writer.writerow(dict(seed=seed, input_id=idx, digits=len(str(n)), n_hex=f"{n:x}",
                                 p=factors[0], q=factors[1], status=status,
                                 reported_factors=";".join("*".join(pair) for pair in reported),
                                 author_wall_ns=info.get("wall_ns", ""), author_process_ns=info.get("cpu_ns", ""),
                                 native_direct_wall_ns=wall, native_direct_thread_ns=cpu))
            target.flush()
    with gzip.open(transcript, "wt", encoding="utf8") as f:
        json.dump(stdout_log, f, separators=(",", ":"))
    clean(checkout)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--worker":
        worker(Path(sys.argv[2]), int(sys.argv[3]))
    elif len(sys.argv) == 4:
        run(*(Path(x) for x in sys.argv[1:]))
    else:
        raise SystemExit("usage: author_reference.py UPSTREAM_CHECKOUT OUTPUT_TSV TRANSCRIPT_JSON_GZ")
