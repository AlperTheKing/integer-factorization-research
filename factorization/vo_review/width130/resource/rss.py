"""Peak resident memory of the existing 130-bit fixture benchmark, one method per process."""
import argparse
import csv
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys

HERE = Path(__file__).resolve().parent
WIDTH = HERE.parent
sys.path.insert(0, str(WIDTH))
from bench import Entry, MASK, Words, bind, measure

ARMS = ("control", "full_scalar", "full_default", "msiqs", "tifa", "flint")


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


class Control:
    """Return the supplied known prime to exercise reconstruction and A4 alone."""
    def call(self, _):
        return Words.from_int(self.label)

    def close(self):
        pass


def child(name, library, a4_path):
    with (WIDTH / "inputs.tsv").open() as src:
        rows = [(r["panel"], int(r["n"]), int(r["p"]), int(r["q"]))
                for r in csv.DictReader(src, delimiter="\t")]
    warm, *measured = rows
    if len(measured) != 60 or warm[0] != "warm":
        raise ValueError("fixture manifest changed")
    a4 = bind(C.CDLL(str(a4_path.resolve())), "a4pair_verdict", [C.c_uint64, C.c_uint64], C.c_int)
    for prime in warm[2:]:
        if a4(prime >> 64, prime & MASK) not in (1, 2):
            raise ValueError("A4 warm-up failed")
    baseline = rss()
    arm = Control() if name == "control" else Entry(name, library)
    initialized = rss()

    def checked(row):
        _, n, p, q = row
        if name == "control":
            arm.label = p
        a, b, va, vb, _, _ = measure(arm, n, a4)
        if (a, b) != (p, q) or va not in (1, 2) or vb not in (1, 2):
            raise ValueError((name, n, a, b))

    try:
        checked(warm)
        warmed = rss()
        for row in measured:
            checked(row)
        panel_peak = rss()
    finally:
        arm.close()
    print(json.dumps({"inputs": len(measured), "baseline": baseline, "initialized": initialized,
                      "warmed": warmed, "panel_peak": panel_peak, "closed": rss()}))


def collect(args):
    paths = {"full_scalar": args.vo_scalar, "full_default": args.vo_default, "msiqs": args.msiqs,
             "tifa": args.tifa, "flint": args.flint}
    hashes = json.loads((WIDTH / "build.json").read_text())["sha256"]
    for name, path in {**paths, "a4": args.a4, "inputs": WIDTH / "inputs.tsv"}.items():
        with path.open("rb") as src:
            digest = hashlib.file_digest(src, "sha256").hexdigest()
        if digest != hashes[name]:
            raise ValueError(f"{name} differs from published timing benchmark")
    with args.output.open("w", newline="") as out:
        cols = ("rep", "arm", "inputs", "baseline", "initialized", "warmed", "panel_peak",
                "closed", "whole_process_peak", "panel_growth")
        writer = csv.DictWriter(out, fieldnames=cols, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for rep, order in enumerate((ARMS, ARMS[::-1]), 1):
            for arm in order:
                command = [sys.executable, "-B", str(Path(__file__).resolve()), "worker", arm,
                           str(paths.get(arm, args.a4)), str(args.a4)]
                # Read the small result first, then reap this exact child including its final peak.
                with subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as process:
                    stdout = process.stdout.read()
                    _, status, usage = os.wait4(process.pid, 0)
                    process.returncode = os.waitstatus_to_exitcode(status)
                    if process.returncode:
                        raise subprocess.CalledProcessError(process.returncode, command)
                row = json.loads(stdout)
                values = [row[key] for key in ("baseline", "initialized", "warmed", "panel_peak", "closed")]
                if values != sorted(values) or usage.ru_maxrss < values[-1]:
                    raise ValueError(("nonmonotone high-water marks", arm, values, usage.ru_maxrss))
                writer.writerow(dict(row, arm=arm, rep=rep, whole_process_peak=usage.ru_maxrss,
                                     panel_growth=row["panel_peak"]-row["baseline"]))


if __name__ == "__main__":
    if sys.platform != "darwin":
        raise SystemExit("This protocol records Darwin getrusage / wait4 resident sizes in bytes.")
    if sys.argv[1:2] == ["worker"]:
        child(sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for option in ("vo-scalar", "vo-default", "msiqs", "tifa", "flint", "a4", "output"):
            parser.add_argument("--"+option, type=Path, required=True)
        collect(parser.parse_args())
