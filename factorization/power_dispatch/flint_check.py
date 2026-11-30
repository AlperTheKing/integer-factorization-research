"""Compare complete residual dispatch with two stock FLINT factoring strategies."""
from collections import Counter, defaultdict
import argparse
import json
import math
import os
from pathlib import Path
import random
import subprocess
import tempfile
import time

from inputs import HERE, SEEDS, STUDY, FAMILIES, read_rows, save_rows
from completion_run import DRIVER, RUST, A4, BRENT, BROAD, COMPLETE, TAIL
from broad_run import WIDE
from parallel_confirmation import PARI, native_dependencies
from flint_smooth28_build import BINARY
from flint_subset import line_until, median_mean
from study import freeze, sha

RESIDUAL = Path("/tmp").resolve() / "factor-power-dispatch/libdispatch_residual.dylib"
ARMS = {"residual": (DRIVER, "res1"), "direct": (DRIVER, "direct"),
        "smooth28": (BINARY, "direct")}
ROTATIONS = range(3)
LIMIT = 2_000_000_000
PINS = HERE / "flint_pins.json"


def selected(panel):
    rows = [c for c in read_rows(HERE / f"{panel}_inputs.tsv.gz") if c["role"] == "formal"
            and c["cell"] in ("0", "3") and c["id"].endswith("-0")]
    cases = {c["id"]: c for c in rows}
    assert len(cases) == len(rows) == 16
    assert set(cases) == {f"{panel}-{f}-{c}-0" for f in FAMILIES for c in (0, 3)}
    return cases


def schedule(cases, panel, rot):
    jobs = [(i, m) for i in sorted(cases) for m in ARMS]
    random.Random(f"dispatch-stock-flint/{SEEDS[panel]}/{rot}").shuffle(jobs)
    return jobs


def manifest():
    libs = {DRIVER, BINARY, RUST, A4, BRENT, WIDE, BROAD, COMPLETE, TAIL, RESIDUAL}
    native, system = native_dependencies(libs)
    native |= {PARI}
    old = json.loads((STUDY / "parallel_confirmation_pins.json").read_text())["sha256"]
    smooth = json.loads((STUDY / "flint_smooth28_build.json").read_text())["sha256"]
    residual = json.loads((HERE / "build.json").read_text())["sha256"]
    for p in native:
        expected = residual[p.name] if p == RESIDUAL else smooth[p.name] if p == BINARY else old[str(p)]
        assert sha(p.read_bytes()) == expected, p
    sources = [Path(__file__).resolve(), HERE/"flint_protocol.md", HERE/"input_audit.json", HERE/"build.json",
               STUDY/"flint_subset.py", STUDY/"flint_smooth28_build.json",
               *(HERE/f"{p}_inputs.tsv.gz" for p in SEEDS)]
    return dict(sha256={str(p): sha(p.read_bytes()) for p in sorted(native | set(sources))},
                system=sorted(system), cap=1, limit_ns=LIMIT, rotations=list(ROTATIONS),
                methods=list(ARMS), cases={p: sorted(selected(p)) for p in SEEDS}, seeds=SEEDS)


def validate_divisor(case, method, divisor):
    n = int(case["n_hex"], 16)
    eligible = int(case["bits"]) >= 192 and int(case["max_exponent"]) == 1
    assert divisor == 0 or method == "residual" and eligible and 1 < divisor < n and n % divisor == 0
    return eligible and method == "residual"


def measure(c, panel, method, rot, order):
    driver, token = ARMS[method]
    seed = SEEDS[panel] + 5689 * rot
    env = {**os.environ, "RESIDUE_LIB": str(RESIDUAL), "DISPATCH_WIDE_LIB": str(WIDE),
           "DISPATCH_COMPLETE_LIB": str(COMPLETE), "SEQUENCE_BROAD_LIB": str(BROAD),
           "SEQUENCE_TAIL_LIB": str(TAIL), "SEQUENCE_BRENT_LIB": str(BRENT), "PROBE_ROTATION_SEED": str(seed)}
    job = dict(id=c["id"], family=c["family"], cell=c["cell"], method=method, rotation=rot, order=order,
               cap=1, seed=seed, status="", external_ns="", wall_ns="", cpu_ns="", setup_ns="", initial_rss="",
               peak_rss="", calls="", output_sha256="", divisor_hex="")
    request = (c["n_hex"] + "\n").encode()
    with tempfile.TemporaryFile() as errors:
        proc = subprocess.Popen([str(driver), token, "1", str(RUST), str(A4)], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=errors, env=env, bufsize=0)
        try:
            setup, _ = line_until(proc.stdout, time.perf_counter_ns() + 10_000_000_000)
            assert len(setup) == 3 and setup[0] == "setup"
            job["setup_ns"], job["initial_rss"] = map(int, setup[1:])
            assert proc.stdin.write(b"3\n") == 2
            warm, _ = line_until(proc.stdout, time.perf_counter_ns() + 10_000_000_000)
            assert warm[0] == "row" and warm[8] == "3^1" and warm[7] == "1"
            start = time.perf_counter_ns()
            assert proc.stdin.write(request) == len(request)
            try:
                row, end = line_until(proc.stdout, start + LIMIT)
            except TimeoutError:
                job.update(status="right-censored", external_ns=LIMIT)
                return job
            proc.stdin.close()
            rss, _ = line_until(proc.stdout, time.perf_counter_ns() + 10_000_000_000)
            assert len(rss) == 2 and rss[0] == "rss" and proc.wait(timeout=10) == 0
            assert proc.stdout.read() == b"" and len(row) == 13 and row[0] == "row"
            assert row[8] == c["factors"] and int(row[7]) == len(c["factors"].split(","))
            assert int(row[6]) == (int(c["max_exponent"]) if method == "residual" else 1)
            divisor = int(row[10], 16)
            assert int(row[9]) == validate_divisor(c, method, divisor) and bool(int(row[12])) == bool(divisor)
            assert 0 < int(row[1]) <= end - start <= LIMIT and int(rss[1]) >= job["initial_rss"]
            job.update(status="ok", external_ns=end-start, wall_ns=int(row[1]), cpu_ns=int(row[2]),
                       peak_rss=int(rss[1]), calls=int(row[7]), output_sha256=sha(row[8].encode()),
                       divisor_hex=row[10])
            return job
        except Exception as exc:
            errors.seek(0)
            raise RuntimeError((c["id"], method, rot, errors.read(2048))) from exc
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            proc.stdin.close()
            proc.stdout.close()


def run(panel):
    cases, records = selected(panel), []
    for rot in ROTATIONS:
        for order, (ident, method) in enumerate(schedule(cases, panel, rot)):
            records.append(measure(cases[ident], panel, method, rot, order))
        save_rows(HERE / f"flint_{panel}_calls.tsv.gz", records)
        print(panel, rot + 1, Counter(r["method"] for r in records if r["status"] != "ok"), flush=True)


def report(panel):
    cases = selected(panel)
    rows = read_rows(HERE / f"flint_{panel}_calls.tsv.gz")
    assert len(rows) == 3 * 3 * len(cases)
    groups = defaultdict(list)
    for rot in ROTATIONS:
        order = sorted((r for r in rows if int(r["rotation"]) == rot), key=lambda r:int(r["order"]))
        assert [(r["id"], r["method"]) for r in order] == schedule(cases, panel, rot)
        for j, r in enumerate(order):
            c = cases[r["id"]]
            assert (r["family"], r["cell"]) == (c["family"], c["cell"])
            assert int(r["order"]) == j and int(r["cap"]) == 1 and int(r["seed"]) == SEEDS[panel] + 5689*rot
            if r["status"] == "ok":
                assert r["output_sha256"] == sha(c["factors"].encode())
                assert int(r["calls"]) == len(c["factors"].split(","))
                validate_divisor(c, r["method"], int(r["divisor_hex"], 16))
                assert 0 < int(r["wall_ns"]) <= int(r["external_ns"]) <= LIMIT
            else:
                assert r["status"] == "right-censored" and int(r["external_ns"]) == LIMIT
                assert all(not r[k] for k in ("wall_ns", "cpu_ns", "peak_rss", "calls", "divisor_hex", "output_sha256"))
            groups[r["id"], r["method"]].append(r)
    summaries, ratios = [], []
    for family in (*FAMILIES, "all"):
        ids = [i for i, c in cases.items() if family == "all" or c["family"] == family]
        bounds = {}
        for m in ARMS:
            rs = [r for i in ids for r in groups[i,m]]
            censored = sum(r["status"] != "ok" for r in rs)
            lo = median_mean(groups, ids, m, "external_ns", LIMIT)
            hi = median_mean(groups, ids, m, "external_ns", math.inf)
            bounds[m] = (lo, hi)
            summaries.append(dict(panel=panel, family=family, method=m, n=len(ids), requests=len(rs),
                                  censored=censored, low_external_ms=round(lo/1e6, 6), high_external_ms=round(hi/1e6, 6),
                                  internal_ms="" if censored else round(median_mean(groups, ids, m, "wall_ns")/1e6, 6),
                                  a4_observed=sum(int(r["calls"]) for r in rs if r["status"] == "ok")))
        for ref in ("direct", "smooth28"):
            a, b = bounds[ref]
            x, y = bounds["residual"]
            ratios.append(dict(panel=panel, family=family, reference=ref, candidate="residual", n=len(ids),
                               low_ratio=round(a/y, 6), high_ratio=round(b/x, 6)))
    save_rows(HERE / f"flint_{panel}_summary.tsv", summaries)
    save_rows(HERE / f"flint_{panel}_ratios.tsv", ratios)
    print(panel, [(r["method"], r["censored"]) for r in summaries if r["family"] == "all"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("select", "freeze", *SEEDS, "analyze"))
    action = parser.parse_args().action
    if action == "select":
        print([i for p in SEEDS for i in selected(p)])
    elif action == "freeze":
        freeze(PINS, manifest())
    else:
        assert json.loads(PINS.read_text()) == manifest()
        if action == "analyze":
            for p in SEEDS:
                report(p)
        else:
            run(action)
