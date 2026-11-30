"""Freeze both hint modes and both binaries, generate a second disjoint panel, then run three fixed sessions."""
import argparse
import contextlib
import io
import json
from pathlib import Path
from types import SimpleNamespace

import bench


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("stock_default", "stock_balanced", "merged_default", "merged_balanced", "pari", "prefix"):
        p.add_argument(key, type=Path)
    a = p.parse_args()
    bench.SEEDS = (108419, 108421)
    prefix = str(a.prefix)
    panel = Path(prefix + "-inputs.tsv")
    sessions = [
        ("default", a.stock_default, a.merged_default),
        ("balanced", a.stock_balanced, a.merged_balanced),
        ("across", a.stock_default, a.merged_balanced),
    ]
    arms = {}
    for name, stock, candidate in sessions:
        arm = SimpleNamespace(stock=stock, candidate=candidate, file=Path(prefix + f"-{name}-freeze.json"),
                              panel=panel, output=panel, pari=a.pari, prefix=prefix + "-" + name)
        bench.freeze(arm)
        arms[name] = arm
    pins = {name: bench.sha(getattr(a, name))
            for name in ("stock_default", "stock_balanced", "merged_default", "merged_balanced")}
    with Path(prefix + "-freeze.json").open("x") as f:
        json.dump(dict(sha256=pins, seeds=bench.SEEDS, rounds=bench.ROUNDS,
                       wrapper_sha256=bench.sha(Path(__file__)),
                       harness_sha256=bench.sha(Path(bench.__file__)), sessions=list(arms)), f, indent=2)
        f.write("\n")
    for arm in arms.values():
        bench.check_freeze(arm)
    bench.generate(arms["default"])
    for arm in arms.values():
        bench.bench(arm)
    with Path(prefix + "-summary.tsv").open("x") as f:
        for i, (name, arm) in enumerate(arms.items()):
            summary = io.StringIO()
            with contextlib.redirect_stdout(summary):
                bench.summarize(SimpleNamespace(cases=Path(arm.prefix + "-cases.tsv")))
            head, *data = summary.getvalue().splitlines()
            if i == 0:
                f.write("session\t" + head + "\n")
            for row in data:
                f.write(name + "\t" + row + "\n")


if __name__ == "__main__":
    main()
