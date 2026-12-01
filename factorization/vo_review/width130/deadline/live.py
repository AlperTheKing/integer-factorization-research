"""Live deadline measurement on the published confirmation panel (Darwin)."""
import argparse
import csv
import ctypes as C
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import select
import signal
from statistics import mean
import struct
import sys
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from bench import Entry, bind, measure

DEADLINE = 632_541
MANIFEST = "3a09f105843eaa9a4e7efa6fc737c34fe4be03290c85292ee699d3d7cbc0aed5"
STAMP = struct.Struct(">Q")
RESULT = struct.Struct(">Q16s16sBB")
ARMS = ("tifa", "full_default", "deadline")


def hashfile(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stop_child(pid):
    """Reap the owned process, sending SIGKILL only while the child is outstanding."""
    try:
        done, _ = os.waitpid(pid, os.WNOHANG)
    except ChildProcessError:
        return
    if done == 0:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        os.waitpid(pid, 0)


def receive(fd, size):
    data = os.read(fd, size)
    if len(data) != size:
        raise RuntimeError("incomplete result from TIFA worker")
    return data


def worker(fd, tifa, n, a4):
    try:
        begin = monotonic_ns()
        os.write(fd, STAMP.pack(begin))
        p, q, vp, vq, _, _ = measure(tifa, n, a4)
        finish = monotonic_ns()
        packet = RESULT.pack(finish, p.to_bytes(16, "big"), q.to_bytes(16, "big"), vp, vq)
        os.write(fd, packet)
        os._exit(0)
    except BaseException:
        os._exit(2)


def attempt(tifa, n, a4):
    read_fd, write_fd = os.pipe()
    try:
        pid = os.fork()
    except BaseException:
        os.close(read_fd)
        os.close(write_fd)
        raise
    if pid == 0:
        os.close(read_fd)
        worker(write_fd, tifa, n, a4)
    os.close(write_fd)
    try:
        if not select.select([read_fd], [], [], 5.0)[0]:
            raise RuntimeError("TIFA child failed to start")
        start, = STAMP.unpack(receive(read_fd, STAMP.size))
        cutoff = start + DEADLINE
        remaining = max(0, cutoff - monotonic_ns()) / 1e9
        if not select.select([read_fd], [], [], remaining)[0]:
            return None, "timeout", start
        finish, p, q, vp, vq = RESULT.unpack(receive(read_fd, RESULT.size))
        _, status = os.waitpid(pid, 0)
        if os.waitstatus_to_exitcode(status) != 0:
            raise RuntimeError("TIFA worker failed")
        if finish > cutoff:
            return None, "late", start
        return (int.from_bytes(p, "big"), int.from_bytes(q, "big"), vp, vq), "tifa", start
    finally:
        stop_child(pid)
        os.close(read_fd)


def execute(name, n, tifa, vo, a4):
    started = monotonic_ns()
    if name == "deadline":
        pair, route, child_start = attempt(tifa, n, a4)
        reaped = monotonic_ns()
        if pair is None:
            pair = measure(vo, n, a4)[:4]
        return pair, (monotonic_ns()-started, route, child_start-started, reaped-child_start)
    pair = measure(tifa if name == "tifa" else vo, n, a4)[:4]
    return pair, (monotonic_ns()-started, name, "", "")


def run(args):
    manifest = HERE / "inputs.tsv"
    if hashfile(manifest) != MANIFEST:
        raise ValueError("fixture digest differs from fixed confirmation panel")
    hashes = json.loads((HERE / "build.json").read_text())["sha256"]
    for name, path in (("tifa", args.tifa), ("full_default", args.vo), ("a4", args.a4)):
        if hashfile(path) != hashes[name]:
            raise ValueError(f"{name} digest differs from the original benchmark")
    with manifest.open() as src:
        rows = [(r["panel"], int(r["idx"]), int(r["width"]), int(r["n"]), int(r["p"]), int(r["q"]))
                for r in csv.DictReader(src, delimiter="\t")]
    warm, *rows = rows
    if warm[0] != "warm" or len(rows) != 60:
        raise ValueError("incomplete manifest")
    tifa = Entry("tifa", args.tifa)
    vo = Entry("full_default", args.vo)
    a4 = bind(C.CDLL(str(args.a4.resolve())), "a4pair_verdict", [C.c_uint64, C.c_uint64], C.c_int)
    calls = []
    try:
        for arm in ARMS:
            (p, q, vp, vq), _ = execute(arm, warm[3], tifa, vo, a4)
            if (p, q) != warm[4:] or vp not in (1, 2) or vq not in (1, 2):
                raise ValueError("warm-up failed")
        for rep in range(3):
            rng = random.Random(603919+rep)
            order = list(rows)
            rng.shuffle(order)
            for panel, idx, width, n, expected_p, expected_q in order:
                arms = list(ARMS)
                rng.shuffle(arms)
                for slot, name in enumerate(arms):
                    (p, q, vp, vq), (total, route, launch, child) = execute(name, n, tifa, vo, a4)
                    if (p, q) != (expected_p, expected_q) or p*q != n or vp not in (1, 2) or vq not in (1, 2):
                        raise ValueError((name, n, p, q, vp, vq))
                    calls.append(dict(panel=panel, idx=idx, width=width, rep=rep, slot=slot, arm=name,
                                      p=p, q=q, a4_p=vp, a4_q=vq, route=route, full_ns=total,
                                      launch_ns=launch, child_start_to_reap_ns=child))
    finally:
        tifa.close()
        vo.close()
    with gzip.open(args.out / "live.tsv.gz", "wt", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=calls[0].keys(), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(calls)
    trials = [r for r in calls if r["arm"] == "deadline"]
    aborted = [r for r in trials if r["route"] != "tifa"]
    summary = {"deadline_ns": DEADLINE, "fixture_sha256": MANIFEST, "calls": len(calls),
               "mean_full_ns": {a: mean(r["full_ns"] for r in calls if r["arm"] == a) for a in ARMS},
               "deadline_routes": {s: sum(r["route"] == s for r in trials) for s in ("tifa", "timeout", "late")},
               "mean_launch_ns": mean(r["launch_ns"] for r in trials),
               "mean_ns_from_deadline_to_reap_on_fallback":
                   mean(r["child_start_to_reap_ns"]-DEADLINE for r in aborted) if aborted else None}
    (args.out / "live_summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    if sys.platform != "darwin":
        raise SystemExit("The recorded fork/pipe experiment uses Darwin.")
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("vo", "tifa", "a4", "out"):
        parser.add_argument("--"+name, required=True, type=Path)
    run(parser.parse_args())
