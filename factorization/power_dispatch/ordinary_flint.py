"""Run and audit the conventional and matched FLINT completions on uniform K/L."""
import argparse
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import random
from statistics import mean, median
import subprocess
import tempfile
import time

from ordinary import HERE, SEEDS, WIDTHS, read_rows, save_rows, freeze
from bench import A4, RUST, DRIVER, RESIDUAL, sha
from flint_leaf_build import BINARY as LEAF
from tifa_build import BINARY as TIFA
from tifa_check import validate as validate_tifa
from tifa_run import inputs
from flint_smooth28_build import BINARY as SMOOTH
from flint_subset import line_until

ARMS = {"direct": (DRIVER, "direct"), "smooth28": (SMOOTH, "direct"),
        "pari": (DRIVER, "parifull"), "tifa": (TIFA, "tifafull"),
        "power_flint": (DRIVER, "rust1"), "residual": (DRIVER, "res1"), "residual_flint": (LEAF, "res1flint")}
SPLIT = ("residual", "residual_flint")
CONVENTIONAL = ("direct", "smooth28", "pari", "tifa")
LIMIT = 3_000_000_000
ROTS = range(3)
PINS = HERE/"ordinary_flint_pins.json"
DESIGN = HERE/"ordinary_flint_design.json"


def design():
    parent = HERE.parent/"power_sequence"
    files = [Path(__file__).resolve(), HERE/"ordinary_flint_protocol.md", HERE/"flint_leaf_build.json",
             HERE/"flint_leaf_build.py", HERE/"ordinary_design.json", HERE/"ordinary_pins.json",
             HERE/"tifa_build.json", HERE/"tifa_check.py", HERE/"tifa_run.py", HERE/"tifa_pins.json",
             HERE/"flint_pins.json", parent/"flint_subset.py", parent/"flint_smooth28_build.json",
             DRIVER, LEAF, TIFA, SMOOTH, RESIDUAL, RUST, A4]
    return dict(arms={m:[str(p), t] for m,(p,t) in ARMS.items()}, width=WIDTHS, formal_per_width=8,
                deadline_ns=LIMIT, seeds=SEEDS, rotations=list(ROTS),
                sha256={str(f):sha(f.read_bytes()) for f in files})


def manifest():
    current = design()
    assert json.loads(DESIGN.read_text()) == json.loads(json.dumps(current))
    old = json.loads((HERE/"flint_pins.json").read_text())["sha256"]
    local = json.loads((HERE/"flint_leaf_build.json").read_text())["sha256"]
    tifa = json.loads((HERE/"tifa_build.json").read_text())
    for p in (DRIVER, RUST, A4, RESIDUAL, SMOOTH):
        assert old[str(p)] == sha(p.read_bytes())
    assert tifa["driver_hash"] == sha(TIFA.read_bytes()) and local[str(LEAF)] == sha(LEAF.read_bytes())
    raw = json.loads((HERE/"ordinary_pins.json").read_text())["sha256"]
    for panel in SEEDS:
        p = HERE/f"{panel}_inputs.tsv.gz"
        assert raw[str(p)] == sha(p.read_bytes())
    return dict(design=sha(DESIGN.read_bytes()), archives={p:raw[str(HERE/f"{p}_inputs.tsv.gz")] for p in SEEDS})


def schedule(panel, rot, ids):
    jobs = [(i,m) for i in sorted(ids) for m in ARMS]
    random.Random(f"uniform-FLINT-leaves/{SEEDS[panel]}/{rot}").shuffle(jobs)
    return jobs


def check(row, c, method):
    n, e = int(c["n_hex"],16), int(c["max_exponent"])
    if method == "tifa":
        validate_tifa(row, c["factors"], e, n, method)
        return
    assert len(row) == 13 and row[0] == "row" and c["factors"] == row[8]
    assert int(row[7]) == len(c["factors"].split(",")) and int(row[6]) == (e if method in (*SPLIT, "power_flint") else 1)
    eligible = method in SPLIT and n.bit_length() >= 192 and e == 1
    d = int(row[10],16)
    assert int(row[9]) == eligible and (not d or eligible and 1 < d < n and n%d == 0)
    assert bool(d) == bool(int(row[12]))


def measure(c, method, panel, rot, order):
    seed = SEEDS[panel] + 5689*rot
    driver, token = ARMS[method]
    record = dict(id=c["id"], width=c["bits"], method=method, rotation=rot, order=order, seed=seed,
                  status="", error="", external_ns="", wall_ns="", cpu_ns="", stage_ns="", search_ns="",
                  factor_ns="", a4_ns="", setup_ns="", launch_warm_ns="", peak_rss="", calls="", digest="",
                  divisor_hex="", pieces="", tifa_calls="", pari_fallbacks="")
    env = {**os.environ, "RESIDUE_LIB":str(RESIDUAL), "PROBE_ROTATION_SEED":str(seed)}
    cmd = [str(driver), token, "1", str(RUST), str(A4)]
    with tempfile.TemporaryFile() as err:
        launch = time.perf_counter_ns()
        proc = subprocess.Popen(cmd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, bufsize=0)
        try:
            setup, _ = line_until(proc.stdout, launch + 20_000_000_000)
            assert len(setup) == 3 and setup[0] == "setup"
            record["setup_ns"] = int(setup[1])
            assert proc.stdin.write(b"3\n") == 2
            warm, end = line_until(proc.stdout, time.perf_counter_ns()+20_000_000_000)
            check(warm, dict(n_hex="3", max_exponent="1", factors="3^1"), method)
            record["launch_warm_ns"] = end-launch
            data = (c["n_hex"]+"\n").encode()
            start = time.perf_counter_ns()
            assert proc.stdin.write(data) == len(data)
            try:
                row, end = line_until(proc.stdout, start+LIMIT)
            except TimeoutError:
                record.update(status="timeout", external_ns=LIMIT)
                return record
            elapsed = end-start
            proc.stdin.close()
            rss, _ = line_until(proc.stdout, time.perf_counter_ns()+10_000_000_000)
            assert rss[0] == "rss" and proc.wait(timeout=10) == 0 and proc.stdout.read() == b""
            check(row, c, method)
            assert 0 < int(row[1]) <= elapsed <= LIMIT
            record.update(status="ok", external_ns=elapsed, wall_ns=row[1], cpu_ns=row[2],
                          stage_ns=row[3], search_ns=row[11], factor_ns=row[4], a4_ns=row[5],
                          peak_rss=rss[1], calls=row[7], digest=sha(row[8].encode()), divisor_hex=row[10],
                          pieces=row[12], tifa_calls=row[13] if method=="tifa" else 0,
                          pari_fallbacks=row[14] if method=="tifa" else 0)
        except (RuntimeError, OSError, AssertionError, TimeoutError, subprocess.SubprocessError) as exc:
            err.seek(0)
            record.update(status="failed", error=repr(exc)+" "+err.read(256).decode(errors="replace").replace("\n"," "))
        finally:
            if proc.poll() is None:proc.kill()
            proc.wait()
            proc.stdin.close()
            proc.stdout.close()
    return record


def run(panel):
    cases = inputs(panel)
    records = []
    for rot in ROTS:
        for order,(i,m) in enumerate(schedule(panel, rot, cases)):
            records.append(measure(cases[i], m, panel, rot, order))
        save_rows(HERE/f"ordinary_flint_{panel}_calls.tsv.gz", records)
        print(panel, rot+1, Counter(r["status"] for r in records), flush=True)


def report(panel):
    cases = inputs(panel)
    raw = read_rows(HERE/f"ordinary_flint_{panel}_calls.tsv.gz")
    original = {(r["id"],r["rotation"]):r for r in read_rows(HERE/f"{panel}_calls.tsv.gz")
                if r["role"]=="formal" and r["method"]=="residual"}
    assert len(cases)==32 and len(original)==96 and len(raw)==32*len(ROTS)*len(ARMS)
    obs = defaultdict(list)
    audit = Counter()
    for rot in ROTS:
        rows = sorted((r for r in raw if int(r["rotation"])==rot), key=lambda r:int(r["order"]))
        assert [(r["id"],r["method"]) for r in rows] == schedule(panel,rot,cases)
        for j,r in enumerate(rows):
            i,m = r["id"],r["method"]
            assert int(r["order"]) == j and r["width"] == cases[i]["bits"] and int(r["seed"]) == SEEDS[panel]+5689*rot
            if r["status"]=="ok":
                assert r["digest"]==sha(cases[i]["factors"].encode()) and int(r["calls"])==len(cases[i]["factors"].split(","))
                assert 0<int(r["wall_ns"])<=int(r["external_ns"])<=LIMIT
                if m in SPLIT:
                    control = original[i,str(rot)]
                    assert r["divisor_hex"]==control["divisor_hex"] and r["pieces"]==control["pieces"]
                    audit["matched_prior_splits"]+=1
                else:
                    assert int(r["divisor_hex"],16)==0 and r["pieces"]=="0"
                audit["checked_vectors"]+=1
                audit["A4"]+=int(r["calls"])
            else:
                assert (r["status"]=="timeout" and int(r["external_ns"])==LIMIT) or (r["status"]=="failed" and r["error"])
            obs[i,m].append(r)
    summaries, ratios = [], []
    for width in (*WIDTHS,"all"):
        ids = [i for i,c in cases.items() if width=="all" or int(c["bits"])==width]
        bounds, values = {}, {}
        for m in ARMS:
            rs=[r for i in ids for r in obs[i,m]]
            done=[r for r in rs if r["status"]=="ok"]
            counts=Counter(r["status"] for r in rs)
            s=dict(panel=panel,width=width,method=m,n=len(ids),requests=len(rs),ok=counts["ok"],
                   timeouts=counts["timeout"],failures=counts["failed"],lo_external_ms="",hi_external_ms="",
                   native_ms="",A4=sum(int(r["calls"]) for r in done),peak_MiB=round(max((int(r["peak_rss"]) for r in done),default=0)/2**20,5))
            if not counts["failed"]:
                bound=[]
                for fill in (LIMIT,math.inf):
                    z={i:median(int(r["external_ns"]) if r["status"]=="ok" else fill for r in obs[i,m]) for i in ids}
                    bound.append(mean(z.values()))
                bounds[m]=bound
                s.update(lo_external_ms=round(bound[0]/1e6,6),hi_external_ms=round(bound[1]/1e6,6))
                if not counts["timeout"]:
                    values[m]=z
                    s["native_ms"]=round(mean(median(int(r["wall_ns"]) for r in obs[i,m]) for i in ids)/1e6,6)
            summaries.append(s)
        rng=random.Random(f"paired-FLINT-uniform/{panel}/{width}")
        groups=[[i for i in ids if cases[i]["bits"]==str(w)] for w in WIDTHS]
        draws=[[rng.choice(g) for g in groups for _ in g] for _ in range(5000)]
        contrasts=[(m,"residual_flint") for m in ARMS if m!="residual_flint"]+[(m,"residual") for m in CONVENTIONAL]+[("direct","power_flint")]
        for ref,cand in contrasts:
            r=dict(panel=panel,width=width,reference=ref,candidate=cand,n=len(ids),low_ratio="",high_ratio="",low95="",high95="",wins="")
            if ref in bounds and cand in bounds:
                a,b=bounds[ref]; x,y=bounds[cand]
                r.update(low_ratio=round(a/y,6),high_ratio=round(b/x,6))
            if ref in values and cand in values:
                refs, cs=values[ref],values[cand]
                boot=sorted(sum(refs[i] for i in draw)/sum(cs[i] for i in draw) for draw in draws)
                r.update(low95=round(boot[124],6),high95=round(boot[4874],6),wins=sum(refs[i]>cs[i] for i in ids))
            ratios.append(r)
    save_rows(HERE/f"ordinary_flint_{panel}_summary.tsv", summaries)
    save_rows(HERE/f"ordinary_flint_{panel}_ratios.tsv", ratios)
    return dict(audit)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("design","freeze",*SEEDS,"analyze"))
    action=parser.parse_args().action
    if action=="design":freeze(DESIGN,design())
    elif action=="freeze":freeze(PINS,manifest())
    else:
        assert json.loads(PINS.read_text())==manifest()
        if action=="analyze":
            stats={p:report(p) for p in SEEDS}
            (HERE/"ordinary_flint_audit.json").write_text(json.dumps(stats,indent=2)+"\n")
            print(stats)
        else:run(action)
