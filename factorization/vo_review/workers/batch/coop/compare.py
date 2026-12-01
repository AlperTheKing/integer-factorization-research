"""Compare the two published VO208 services on a known 18-product queue."""
import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import sys
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from run import execute

provider_spec = importlib.util.spec_from_file_location("vo_single_input", HERE.parents[1] / "one_input/measure.py")
provider = importlib.util.module_from_spec(provider_spec)
provider_spec.loader.exec_module(provider)
A4, TRANSFER, mounts = provider.A4, provider.TRANSFER, provider.mounts

SERIAL_QUEUE = ("pipeline_native", "one", 2)
PARALLEL_QUEUE = ("native_q8", "dynamic", 1)
ARMS = (SERIAL_QUEUE, PARALLEL_QUEUE)
RECEIPTS = HERE / "receipts.jsonl.gz"


def panel():
    with (TRANSFER / "inputs.tsv").open() as f:
        fixtures = list(csv.DictReader(f, delimiter="\t"))
    scored = [r for r in fixtures if r["group"] == "balanced"]
    warm = [r for r in fixtures if r["group"] == "warm"]
    assert len(scored) == 18 and len(warm) == 6
    return scored, warm


def permutation(fixtures, rotation):
    ordered = fixtures.copy()
    random.Random(f"transfer-batch/jobs/{rotation}").shuffle(ordered)
    return ordered


def run(verify_only):
    runner, providers, pins = mounts()
    published = json.loads((HERE.parents[1] / "one_input/timing_pins.json").read_text())
    keys = ("runner", "inputs", "A4", "pipeline_native/retained.dylib", "native_q8/retained.dylib")
    selected = {key: pins[key] for key in keys}
    assert all(published[key] == value for key, value in selected.items())
    for path in (HERE / "protocol.md", Path(__file__), HERE.parent / "run.py"):
        selected[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    (HERE / "pins.json").write_text(json.dumps(selected, indent=2, sort_keys=True) + "\n")
    if verify_only:
        return
    scored, warm = panel()
    results = []
    for rotation in range(3):
        ordered = permutation(scored, rotation)
        arms = list(ARMS)
        random.Random(f"cooperative-batch/services/{rotation}").shuffle(arms)
        for config in arms:
            receipt = execute(runner, A4, providers[config[0]], config, rotation, ordered, warm[2 * rotation])
            results.append(receipt)
            with gzip.open(RECEIPTS, "wt") as f:
                for result in results:
                    f.write(json.dumps(result, separators=(",", ":")) + "\n")
            print(f"Completed block {len(results)}/6", flush=True)


def write_table(filename, rows):
    with (HERE / filename).open("w") as f:
        writer = csv.DictWriter(f, list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def audit():
    scored, warm = panel()
    with gzip.open(RECEIPTS, "rt") as f:
        receipts = [json.loads(line) for line in f]
    blocks = {}
    for result in receipts:
        rotation = result["rotation"]
        cfg = (result["arm"], result["mode"], result["cap"])
        assert cfg in ARMS and rotation in range(3) and (cfg, rotation) not in blocks
        ordered = permutation(scored, rotation)
        workers = 3 - cfg[2]
        assert result["processes"] == len(result["child_usage"]) == workers
        assert all(c["exitcode"] == 0 for c in result["child_usage"])
        assert result["rss_sum_bytes"] == sum(c["peak_rss_bytes"] for c in result["child_usage"])
        verified, warmed = set(), set()
        for row in result["rows"]:
            assert all(row[k] == result[k] for k in ("arm", "mode", "cap", "rotation", "processes"))
            assert row["driver_mode"] == f"retained{cfg[2]}" and 0 <= row["child"] < workers
            if row["group"] == "warm":
                expected = warm[2 * rotation]
                assert row["dispatch"] == -1 and row["child"] not in warmed
                warmed.add(row["child"])
            else:
                index = row["dispatch"]
                assert row["group"] == "balanced" and index in range(18) and index not in verified
                expected = ordered[index]
                verified.add(index)
            assert (row["n"], row["p"], row["q"]) == tuple(expected[k] for k in ("n_hex", "p_hex", "q_hex"))
            assert int(row["n"], 16) == int(row["p"], 16) * int(row["q"], 16)
            assert {row["p_status"], row["q_status"]} <= {"1", "2"}
            assert row["wall_ns"] >= row["factor_ns"] + row["a4_ns"] > 0 and row["cpu_ns"] > 0
        assert len(warmed) == workers and len(verified) == 18
        assert result["service_cpu_ns"] == sum(r["cpu_ns"] for r in result["rows"] if r["group"] == "balanced")
        blocks[cfg, rotation] = dict(rotation=rotation, arm=cfg[0], processes=workers, workers_per_process=cfg[2],
                                    batch_s=result["batch_ns"] / 1e9, setup_warm_s=result["warm_setup_ns"] / 1e9,
                                    total_through_warm_and_batch_s=(result["batch_ns"] + result["warm_setup_ns"]) / 1e9,
                                    service_cpu_s=result["service_cpu_ns"] / 1e9,
                                    whole_process_cpu_s=sum(c["total_cpu_s"] for c in result["child_usage"]),
                                    sum_peak_MiB=result["rss_sum_bytes"] / 2**20,
                                    diagnostics=sum(bool(c["diagnostic"]) for c in result["child_usage"]))
    assert len(blocks) == len(receipts) == 6
    write_table("blocks.tsv", list(blocks.values()))
    ratios = []
    for rotation in range(3):
        coop, queue = (blocks[cfg, rotation]["batch_s"] for cfg in ARMS)
        ratios.append(dict(rotation=rotation, cooperative_s=coop, independent_s=queue,
                           cooperative_over_independent=coop / queue,
                           faster="independent" if queue < coop else "cooperative" if coop < queue else "tie"))
    write_table("paired.tsv", ratios)
    for cfg in ARMS:
        times = [blocks[cfg, r]["batch_s"] for r in range(3)]
        print(cfg[0], "median", median(times), "seconds; jobs/s", 18 / median(times))
    print("108 scored + 9 warm, 234 A4 checks passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("verify", "run", "audit"))
    action = parser.parse_args().action
    if action == "audit":
        audit()
    else:
        run(verify_only=action == "verify")
