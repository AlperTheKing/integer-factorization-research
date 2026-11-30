"""Interleave five complete single-thread services on the fixed four panels."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from time import perf_counter_ns

from controls import HERE, PREVIOUS, STOCK, RETAINED, sha
sys.path.insert(0, str(PREVIOUS))
from tifa_run import A4, RESIDUAL, RUST, freeze, inputs, line_until, read_rows, save_rows, validate

ARMS = {"stock": STOCK, "retained": RETAINED,
        "oriented": STOCK.parent / "oriented/driver", "carry": STOCK.parent / "carry/driver",
        "paired": STOCK.parent / "paired/tifafull"}
ROTS = range(len(ARMS))
LIMIT = 6_000_000_000
PINS = HERE / "comparison_pins.json"


def cases():
    result = {i: row for panel in "kl" for i, row in inputs(panel).items()}
    for r in read_rows(HERE/"fresh_inputs.tsv.gz"):
        assert r["id"] not in result
        result[r["id"]] = r
    assert len(result) == len({r["n_hex"] for r in result.values()}) == 128
    return result


def schedule(group, rot):
    ids = sorted(group)
    random.Random(f"siqs-complete-input-order-v1/{rot}").shuffle(ids)
    for ident in ids:
        order = list(ARMS)
        random.Random(f"siqs-complete-arm-order-v1/{ident}").shuffle(order)
        for arm in order[rot:] + order[:rot]:
            yield ident, arm


def manifest():
    paths = [HERE/"comparison.md", HERE/"compare.py", HERE/"compare_results.py",
             HERE/"population.json", HERE/"fresh_inputs.tsv.gz", HERE/"controls.json",
             PREVIOUS/"k_inputs.tsv.gz", PREVIOUS/"l_inputs.tsv.gz", PREVIOUS/"tifa_check.py",
             A4, RUST, RESIDUAL, *ARMS.values()]
    return dict(arms={m: str(p) for m,p in ARMS.items()}, limit_ns=LIMIT,
                rotations=list(ROTS), sha256={str(p): sha(p) for p in paths})


def request(c, arm, rot, slot):
    row = dict(id=c["id"], bits=c["bits"], arm=arm, rot=rot, slot=slot, status="failure",
               setup_ns="NA", launch_warm_ns="NA", external_ns="NA", native_ns="NA",
               cpu_ns="NA", a4_ns="NA", a4_calls="NA", fallbacks="NA", peak_bytes="NA",
               vector="NA", error="-")
    env = dict(os.environ, RESIDUE_LIB=str(RESIDUAL), PROBE_ROTATION_SEED=str(42919+rot))
    with tempfile.TemporaryFile() as errors:
        started = perf_counter_ns()
        p = subprocess.Popen([str(ARMS[arm]), "tifafull", "1", str(RUST), str(A4)], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=errors, bufsize=0, env=env)
        try:
            setup,_ = line_until(p.stdout, started+10_000_000_000)
            assert setup[0] == "setup" and len(setup)==3
            row["setup_ns"] = int(setup[1])
            p.stdin.write(b"3\n")
            warm,end = line_until(p.stdout, perf_counter_ns()+10_000_000_000)
            validate(warm, "3^1", 1, 3, "tifa")
            row["launch_warm_ns"] = end-started
            payload = (c["n_hex"]+"\n").encode()
            begin = perf_counter_ns()
            assert p.stdin.write(payload) == len(payload)
            try:
                output,end = line_until(p.stdout, begin+LIMIT)
            except TimeoutError:
                row.update(status="timeout", external_ns=LIMIT)
                return row
            p.stdin.close()
            rss,_ = line_until(p.stdout, perf_counter_ns()+5_000_000_000)
            assert p.wait(timeout=5)==0 and len(rss)==2 and rss[0]=="rss"
            validate(output, c["factors"], int(c["max_exponent"]), int(c["n_hex"],16), "tifa")
            assert 0 < int(output[1]) <= end-begin
            row.update(status="ok", external_ns=end-begin, native_ns=output[1], cpu_ns=output[2],
                       a4_ns=output[5], a4_calls=output[7], fallbacks=output[14],
                       peak_bytes=rss[1], vector=output[8])
        except (RuntimeError, OSError, AssertionError, TimeoutError, ValueError, subprocess.SubprocessError) as exc:
            errors.seek(0)
            row["error"] = (repr(exc)+" "+errors.read(384).decode(errors="replace")).replace("\n"," ")
        finally:
            if p.poll() is None:
                p.kill()
            p.wait()
            if not p.stdin.closed:
                p.stdin.close()
            p.stdout.close()
    return row


def run():
    assert json.loads(PINS.read_text()) == manifest()
    group = cases()
    for rot in ROTS:
        rows = []
        for slot,(ident,arm) in enumerate(schedule(group, rot)):
            rows.append(request(group[ident], arm, rot, slot))
        save_rows(HERE/f"comparison_{rot}.tsv.gz", rows)
        print(rot, Counter(r["status"] for r in rows), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run"))
    if parser.parse_args().action == "freeze":
        freeze(PINS, manifest())
    else:
        run()
