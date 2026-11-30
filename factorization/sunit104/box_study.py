"""Measure complete factor output and the exact reachable square dependencies in a fixed box."""
import argparse
import csv
import gzip
import json
import platform
import random
import statistics
import tempfile
from pathlib import Path
from study import HERE, PANEL, digest, run, write_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    binary = args.binary.resolve()
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    with PANEL.open() as source:
        panel = list(csv.DictReader(source, delimiter="\t"))
    assert len(panel) == 80 and len({r["n_hex"] for r in panel}) == 80
    modes = ("baseline", "box")
    files = ("determinant_protocol.md", "box_search.rs", "box_service.rs", "box_build.py",
             "box_study.py", "study.py", "build.sh", "arithmetic.c", "reference.c")
    freeze = {"sources": {p: digest(HERE / p) for p in files}, "binary": digest(binary),
              "panel": digest(PANEL), "machine": platform.platform(),
              "ordering": "six permutations of inputs; three AB and three BA arm orders"}
    (out / "box-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n")
    all_rows, usage = [], []
    with tempfile.TemporaryDirectory() as temp:
        for repeat in range(6):
            rng = random.Random(0x387742 + repeat)
            inputs = []
            for width in sorted({int(r["bits"]) for r in panel}, reverse=bool(repeat % 2)):
                sub = [r for r in panel if int(r["bits"]) == width]
                rng.shuffle(sub)
                inputs.extend(sub)
            for slot, arm in enumerate(modes[::-1] if repeat % 2 else modes):
                rows, peak = run(binary, arm, inputs, Path(temp))
                all_rows.extend({"repeat": repeat, "slot": slot, **r} for r in rows)
                usage.append(dict(repeat=repeat, slot=slot, arm=arm, rss_bytes=peak))
    write_rows(out / "box-memory.tsv", usage)
    cases = out / "box-cases.tsv"
    write_rows(cases, all_rows)
    (out / "box-cases.tsv.gz").write_bytes(gzip.compress(cases.read_bytes(), mtime=0))
    cases.unlink()
    properties = ("rows", "eligible", "rank", "dependencies", "splitting_dependencies", "native")
    summary = []
    for lo, hi in ((72,104), (112,128)):
        for arm in modes:
            rows = [r for r in all_rows if lo <= int(r["bits"]) <= hi and r["arm"] == arm]
            by_n = {}
            for row in rows:
                by_n.setdefault(row["n_hex"], []).append(row)
            assert len(rows) == 240 and len(by_n) == 40
            totals = {}
            for name in properties:
                assert all(len({v[name] for v in group}) == 1 for group in by_n.values())
                totals[name] = sum(int(g[0][name]) for g in by_n.values())
            summaries = {}
            for field in ("service_ns", "search_ns", "setup_ns"):
                summaries["mean_" + field.replace("ns", "us")] = f"{statistics.mean(int(r[field]) for r in rows)/1000:.3f}"
            med = statistics.mean(statistics.median(int(r["service_ns"]) for r in g)
                                  for g in by_n.values()) / 1000
            summary.append(dict(low=lo, high=hi, arm=arm, inputs=40,
                                **totals, **summaries, mean_paired_median_us=f"{med:.3f}"))
    write_rows(out / "box-summary.tsv", summary)
    print((out / "box-summary.tsv").read_text(), end="")


if __name__ == "__main__":
    main()
