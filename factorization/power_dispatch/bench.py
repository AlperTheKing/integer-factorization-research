"""Run input-only, whole-factorization comparisons with common bounds and A4."""
import argparse
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "power_sequence"
sys.path.insert(0, str(PREVIOUS))
import broad_throughput as queue
from broad_run import BROAD, WIDE
from completion_run import COMPLETE, TAIL
from parallel_confirmation import native_dependencies, PARI
from run import DRIVER, A4, RUST, IMAGE, BRENT, measure, read_rows, save_rows, sha, freeze
from inputs import SEEDS

OUT = Path("/tmp").resolve() / "factor-power-dispatch"
MAIN = OUT / "libdispatch.dylib"
RAW = OUT / "libdispatch_raw.dylib"
RESIDUAL = OUT / "libdispatch_residual.dylib"
CONTROL = OUT / "libdispatch_control.dylib"
ARMS = {"residual": ("res1", RESIDUAL), "singleton": ("res1", MAIN),
        "structured_wide": ("res2", MAIN), "raw_structured": ("resimage", MAIN),
        "raw_wide": ("res1", RAW), "smooth_part": ("res1", CONTROL),
        "stock_residual": ("res2", CONTROL), "wide": ("res1", WIDE),
        "old": ("res2", COMPLETE), "ecm": ("res2", WIDE), "pari": ("parifull", IMAGE)}
PARALLEL = {m: ARMS[m] for m in ("residual", "stock_residual", "wide")}
ROTATIONS = 3


def pins():
    libs = {lib for _, lib in ARMS.values()} | {DRIVER, A4, RUST, IMAGE, BRENT, BROAD, TAIL}
    shared, system = native_dependencies(libs)
    archived = json.loads((PREVIOUS / "parallel_confirmation_pins.json").read_text())["sha256"]
    for path in shared | {PARI}:
        if path.parent != OUT:
            assert sha(path.read_bytes()) == archived[str(path)], path
    sources = [Path(__file__), HERE/"inputs.py", HERE/"protocol.md", HERE/"comparison.md",
               HERE/"build.json", HERE/"controls_build.json",
               PREVIOUS/"run.py", PREVIOUS/"broad_throughput.py", PREVIOUS/"parallel_confirmation.py",
               *(HERE/f"{p}_inputs.tsv.gz" for p in SEEDS)]
    return dict(arms={m: [token, dso.name] for m, (token, dso) in ARMS.items()},
                parallel=list(PARALLEL), rotations=ROTATIONS, seeds=SEEDS,
                sha256={str(p): sha(p.read_bytes()) for p in sorted(shared | {PARI} | set(sources))},
                system_libraries=sorted(system))


def subset(rows):
    out = [r for r in rows if r["role"] == "warm" or r["id"].endswith("-0")]
    assert sum(r["role"] == "formal" for r in out) == 32
    assert sum(r["role"] == "warm" for r in out) == 32
    return out


def throughput(panel, rows):
    queue.ARMS.update(PARALLEL)
    results = []
    for rot in range(ROTATIONS):
        rng = random.Random(f"dispatch-queues-v1/{SEEDS[panel]}/{rot}")
        warm, formal = ([r for r in rows if r["role"] == role] for role in ("warm", "formal"))
        rng.shuffle(warm)
        rng.shuffle(formal)
        roster = [(m, w) for m in PARALLEL for w in (1, 2, 4)]
        rng.shuffle(roster)
        for slot, (method, workers) in enumerate(roster):
            result = queue.run(method, workers, SEEDS[panel] + 5689*rot, warm, formal)
            assert result["A4_calls"] == sum(len(r["factors"].split(",")) for r in formal)
            results.append(dict(rotation=rot, slot=slot, **result))
        save_rows(HERE/f"{panel}_queues.tsv", results)
        print(panel, "queue rotation", rot+1, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("freeze", "latency", "parallel", "queue"))
    parser.add_argument("panels", nargs="*")
    args = parser.parse_args()
    frozen = HERE/"pins.json"
    current = pins()
    if args.task == "freeze":
        freeze(frozen, current)
    else:
        assert json.loads(frozen.read_text()) == current
        for panel in args.panels or SEEDS:
            rows = read_rows(HERE/f"{panel}_inputs.tsv.gz")
            if args.task == "latency":
                measure(panel, SEEDS[panel], ARMS, (1,), ROTATIONS, rows, HERE, "dispatch")
            elif args.task == "parallel":
                measure("parallel_"+panel, SEEDS[panel], PARALLEL, (1, 2), ROTATIONS,
                        subset(rows), HERE, "dispatch-parallel")
            else:
                throughput(panel, subset(rows))
