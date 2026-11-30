"""Replay the panels outside the timing run and count actual FLINT worker dispatches."""
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess

from driver_check import A4, DRIVER, HERE, METHODS, RUST

FLINT = Path("/private/tmp/asal-flint-dev/prefix")
GMP = Path("/opt/homebrew/opt/gmp")
OUT = DRIVER.parent


def main():
    probe = OUT / "pool_probe.dylib"
    control = OUT / "pool_positive"
    for args in (["-dynamiclib", HERE/"pool_probe.c", "-o", probe],
                 ["-I"+str(FLINT/"include"), "-I"+str(GMP/"include"), HERE/"pool_positive.c",
                  "-L"+str(FLINT/"lib"), "-lflint", "-o", control]):
        subprocess.run(["clang", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", *args], check=True)
    env = dict(os.environ, DYLD_INSERT_LIBRARIES=str(probe))

    def measure(args, payload=""):
        p = subprocess.run(args, input=payload, text=True, capture_output=True, check=True, env=env)
        traces = [x for x in p.stderr.splitlines() if x.startswith("pool-probe\t")]
        assert len(traces) == 1, p.stderr
        dispatches, signals, unknown = map(int, traces[0].split("\t")[1:])
        return dict(dispatches=dispatches, signals=signals, unresolved_callers=unknown)

    positive = measure([control])
    assert positive["dispatches"] == 1, positive
    groups = []
    for panel in ("first", "repeat"):
        with gzip.open(HERE/f"{panel}_inputs.tsv.gz", "rt") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        payload = "".join(row["n_hex"]+"\n" for row in rows)
        for cap in ("1", "2"):
            for method in METHODS:
                obs = measure([DRIVER, method, cap, RUST, A4], payload)
                groups.append(dict(panel=panel, cap=int(cap), method=method, inputs=len(rows), **obs))
    paths = [HERE / "pool_probe.c", HERE / "pool_positive.c", Path(__file__), control, probe, DRIVER]
    report = dict(positive_control=positive, replays=groups,
                  sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    (HERE/"pool_check.json").write_text(json.dumps(report, indent=2)+"\n")
    print("actual stock FLINT task dispatches:", sum(x["dispatches"] for x in groups))


if __name__ == "__main__":
    main()
