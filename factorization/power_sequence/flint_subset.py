"""Matched single-worker FLINT completion check on the preselected G/H subset."""
import argparse
from collections import Counter, defaultdict
import json
import math
import os
import random
import select
import statistics
import subprocess
import tempfile
import time

from completion_run import A4, BRENT, BROAD, COMPLETE, DRIVER, HERE, PRIMARY, RUST, TAIL
from flint_smooth28_build import BINARY
from panels import read_rows, save_rows
from run import freeze, sha
from sequence_build import digest

ARMS = {"complete": (DRIVER, "res2"), "direct": (DRIVER, "direct"),
        "smooth28": (BINARY, "direct")}
ROTATIONS = range(3)
LIMIT = 2_000_000_000
PINS = HERE / "flint_subset_pins.json"


def selected(panel):
    widths = (21, 23, 25, 27)
    rows = [c for c in read_rows(HERE / f"{panel}_inputs.tsv.gz") if c["role"] == "formal"
            and c["id"].rsplit("-", 1)[1] in ("0", "1")]
    assert len(rows) == 8
    assert {r["id"] for r in rows} == {f"{panel}-large-base-{w}-{i}" for w in widths for i in (0, 1)}
    for c in rows:
        assert int(c["s"]).bit_length() == widths[int(c["cell"])]
        factors = [t.split("^") for t in c["factors"].split(",")]
        assert math.prod(int(p, 16)**int(e) for p,e in factors) == int(c["n_hex"], 16)
    return {c["id"]:c for c in rows}


def schedule(roster, panel, rot):
    jobs = [(ident, method) for ident in sorted(roster) for method in ARMS]
    random.Random(f"stock-flint-completion/{PRIMARY[panel]}/{rot}").shuffle(jobs)
    return jobs


def manifest():
    completion = json.loads((HERE / "completion_pins.json").read_text())["hashes"]
    smooth = json.loads((HERE / "flint_smooth28_build.json").read_text())["sha256"]
    binaries = [DRIVER, RUST, A4, COMPLETE, BROAD, TAIL, BRENT, *(HERE / f"{p}_inputs.tsv.gz" for p in PRIMARY)]
    for f in binaries:
        assert digest(f) == completion[f.name], f
    assert digest(BINARY) == smooth[BINARY.name]
    files = [*binaries, BINARY, HERE/"flint_subset.py", HERE/"flint_subset.md", HERE/"flint_smooth28_build.json"]
    return dict(hashes={p.name:digest(p) for p in files}, methods=list(ARMS), cap=1, limit_ns=LIMIT,
                cases={p:sorted(selected(p)) for p in PRIMARY}, seeds=PRIMARY, rotations=list(ROTATIONS))


def line_until(pipe, deadline):
    data = bytearray()
    while True:
        remain = (deadline - time.perf_counter_ns()) / 1e9
        if remain <= 0 or not select.select([pipe], [], [], remain)[0]:
            raise TimeoutError
        chunk = os.read(pipe.fileno(), 65536)
        if not chunk:
            raise RuntimeError("unexpected driver EOF")
        end = time.perf_counter_ns()
        if end > deadline:
            raise TimeoutError
        data.extend(chunk)
        if data.endswith(b"\n"):
            assert data.count(b"\n") == 1, data[:128]
            return data[:-1].decode("ascii").split("\t"), end


def measure(c, panel, method, rot, order):
    driver, token = ARMS[method]
    seed = PRIMARY[panel] + rot * 5689
    env = dict(os.environ, RESIDUE_LIB=str(COMPLETE), SEQUENCE_BROAD_LIB=str(BROAD),
               SEQUENCE_TAIL_LIB=str(TAIL), SEQUENCE_BRENT_LIB=str(BRENT), PROBE_ROTATION_SEED=str(seed))
    job = dict(id=c["id"], width=int(c["s"]).bit_length(), method=method, cap=1, rotation=rot,
               order=order, seed=seed, status="", external_ns="", wall_ns="", cpu_ns="", setup_ns="",
               initial_rss="", peak_rss="", calls="", output_sha256="", divisor_hex="")
    request = (c["n_hex"] + "\n").encode()
    with tempfile.TemporaryFile() as errors:
        proc = subprocess.Popen([str(driver), token, "1", str(RUST), str(A4)], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=errors, bufsize=0, env=env)
        try:
            setup, _ = line_until(proc.stdout, time.perf_counter_ns() + 10_000_000_000)
            assert len(setup) == 3 and setup[0] == "setup"
            job["setup_ns"], job["initial_rss"] = map(int, setup[1:])
            proc.stdin.write(b"3\n")
            warm, _ = line_until(proc.stdout, time.perf_counter_ns() + 10_000_000_000)
            assert warm[0] == "row" and warm[8] == "3^1" and warm[7] == "1"
            start = time.perf_counter_ns()
            # n is small enough for an atomic single pipe write on this panel.
            assert proc.stdin.write(request) == len(request)
            try:
                fields, end = line_until(proc.stdout, start + LIMIT)
            except TimeoutError:
                job.update(status="right-censored", external_ns=LIMIT)
                return job
            elapsed = end - start
            proc.stdin.close()
            rss, _ = line_until(proc.stdout, time.perf_counter_ns() + 10_000_000_000)
            assert len(rss) == 2 and rss[0] == "rss"
            assert proc.wait(timeout=10) == 0 and proc.stdout.read() == b""
            assert fields[0] == "row" and len(fields) == 13
            assert fields[8] == c["factors"] and int(fields[7]) == len(c["factors"].split(","))
            assert int(fields[6]) == 1 and int(fields[9]) == int(method == "complete")
            expected = int(c["s"]) if method == "complete" else 0
            assert int(fields[10], 16) == expected
            assert bool(int(fields[12])) == bool(expected)
            assert 0 < int(fields[1]) <= elapsed and int(rss[1]) >= job["initial_rss"]
            job.update(status="ok", external_ns=elapsed, wall_ns=int(fields[1]), cpu_ns=int(fields[2]),
                       peak_rss=int(rss[1]), calls=int(fields[7]), output_sha256=sha(fields[8].encode()),
                       divisor_hex=fields[10])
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
    records = []
    roster = selected(panel)
    for rot in ROTATIONS:
        for order, (ident, method) in enumerate(schedule(roster, panel, rot)):
            records.append(measure(roster[ident], panel, method, rot, order))
        save_rows(HERE / f"flint_subset_{panel}_calls.tsv.gz", records)
        print(panel, rot+1, Counter(r["method"] for r in records if r["status"] != "ok"), flush=True)


def median_mean(by_id, ids, method, metric, replace=None):
    return statistics.mean(statistics.median(
        float(r[metric]) if r["status"] == "ok" else replace for r in by_id[i,method]) for i in ids)


def report(panel):
    rows = read_rows(HERE / f"flint_subset_{panel}_calls.tsv.gz")
    cases = selected(panel)
    assert len(rows) == len(cases)*len(ARMS)*len(ROTATIONS)
    groups = defaultdict(list)
    for rot in ROTATIONS:
        jobs = schedule(cases, panel, rot)
        rotation = sorted((r for r in rows if int(r["rotation"]) == rot), key=lambda r:int(r["order"]))
        assert [(r["id"],r["method"]) for r in rotation] == jobs
        for order,r in enumerate(rotation):
            c = cases[r["id"]]
            assert int(r["order"]) == order and int(r["width"]) == int(c["s"]).bit_length()
            assert int(r["cap"]) == 1 and int(r["seed"]) == PRIMARY[panel]+5689*rot
            if r["status"] == "ok":
                assert sha(c["factors"].encode()) == r["output_sha256"]
                assert int(r["calls"]) == len(c["factors"].split(","))
                assert int(r["divisor_hex"],16) == (int(c["s"]) if r["method"] == "complete" else 0)
                assert 0 < int(r["wall_ns"]) <= int(r["external_ns"]) <= LIMIT
            else:
                assert r["status"] == "right-censored" and int(r["external_ns"]) == LIMIT
                assert all(not r[k] for k in ("wall_ns","cpu_ns","output_sha256","calls","peak_rss","divisor_hex"))
            groups[r["id"],r["method"]].append(r)
    summary,ratios=[],[]
    for w in (21,23,25,27,"all"):
        ids = [i for i,c in cases.items() if w=="all" or int(c["s"]).bit_length()==w]
        bounds={}
        for m in ARMS:
            records = [r for i in ids for r in groups[i,m]]
            censored = sum(r["status"]!="ok" for r in records)
            low = median_mean(groups,ids,m,"external_ns",LIMIT)
            high = median_mean(groups,ids,m,"external_ns",math.inf)
            bounds[m]=(low, high)
            summary.append(dict(panel=panel,width=w,method=m,n=len(ids),requests=len(records),censored=censored,
                external_median_mean_min_ms=round(low/1e6,6),external_median_mean_max_ms=round(high/1e6,6),
                full_panel_internal_ms="" if censored else round(median_mean(groups,ids,m,"wall_ns")/1e6,6),
                a4_observed=sum(int(r["calls"]) for r in records if r["status"]=="ok")))
        for m in ("direct","smooth28"):
            lo,hi=bounds[m]
            clo,chi=bounds["complete"]
            ratios.append(dict(panel=panel,width=w,reference=m,candidate="complete",n=len(ids),
                         reference_over_candidate_min=round(lo/chi,6),reference_over_candidate_max=round(hi/clo,6)))
    save_rows(HERE/f"flint_subset_{panel}_summary.tsv",summary)
    save_rows(HERE/f"flint_subset_{panel}_ratios.tsv",ratios)
    print(panel, [(r["method"], r["censored"]) for r in summary if r["width"]=="all"], flush=True)


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("select","freeze","g","h","analyze"))
    act=ap.parse_args().action
    if act=="select":
        print("\n".join(ident for p in PRIMARY for ident in selected(p)))
    elif act=="freeze":
        freeze(PINS,manifest())
    else:
        assert json.loads(PINS.read_text())==manifest()
        if act=="analyze":
            for name in PRIMARY: report(name)
        else:
            run(act)
