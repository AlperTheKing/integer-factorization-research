"""Measure four resident ECM/sieve combinations on fixed one- and two-worker queues."""
from collections import Counter
import json
import os
import random
from statistics import median
import sys
from unittest.mock import patch

from cross_study import DEFAULT, FACTORS, HERE, PIN, cases, digest, freeze, read_rows, save_rows
import queue_study as queue

MANIFEST = HERE / "cross_batch_pins.json"
FILES = [HERE / f"cross_batch_{name}" for name in ("waves.tsv", "workers.tsv", "rows.tsv.gz")]


def prepare():
    group = {i: r for i, r in cases().items() if r["panel"] in ("aa", "ab") and int(i.split("-")[-1]) < 4}
    assert len(group) == 32
    schedule, orders = [], []
    for block in range(4):
        ids = sorted(group)
        random.Random(f"factorial-batch-input/{block}").shuffle(ids)
        orders.append(ids)
        positions = [[a, k] for a in FACTORS for k in (1, 2)]
        random.Random(f"factorial-batch-arm/{block // 2}").shuffle(positions)
        schedule.append(positions if block % 2 == 0 else list(reversed(positions)))
    deps = [HERE/"cross_batch.py", PIN, HERE/"cross_inputs.tsv.gz", HERE/"cross_protocol.md", queue.__file__]
    from pathlib import Path
    return group, dict(schedule=schedule, orders=orders, deadline_seconds=queue.LIMIT,
                       hashes={str(p):digest(Path(p)) for p in deps})


def run(group, plan):
    assert not any(p.exists() for p in FILES)
    waves, workers, rows = [], [], []
    with patch.dict(queue.DRIVERS, {a: p for a, (p, env) in FACTORS.items()}, clear=True):
        for b, sched in enumerate(plan["schedule"]):
            for pos, (arm, n) in enumerate(sched):
                with patch.dict(os.environ, DEFAULT | FACTORS[arm][1]):
                    wave, wr, rr = queue.run_wave(group, plan["orders"][b], b, pos, arm, n)
                waves.append(wave)
                workers.extend(wr)
                rows.extend(rr)
            print(b, Counter(r["status"] for r in waves if r["block"]==b), flush=True)
    for p, data in zip(FILES, (waves, workers, rows), strict=True):
        save_rows(p, data)


def analyze(group, plan):
    waves, workers, rows = [read_rows(p) for p in FILES]
    assert len(waves) == 32
    times, rss = {}, {}
    a4, fallbacks = 0, 0
    for wave in waves:
        b, pos, k = (int(wave[x]) for x in ("block", "slot", "workers"))
        arm = wave["arm"]
        assert plan["schedule"][b][pos] == [arm, k] and (arm,k,b) not in times
        ts = int(wave["wall_ns"]) if wave["status"] == "ok" else None
        times[arm,k,b] = ts
        rss[arm,k,b] = int(wave["worker_peak_sum_bytes"])
        if ts is None:
            continue
        ws = [r for r in workers if r["block"]==str(b) and r["slot"]==str(pos)]
        rs = [r for r in rows if r["block"]==str(b) and r["slot"]==str(pos)]
        assert len(ws)==k and sum(int(r["os_peak_bytes"]) for r in ws)==rss[arm,k,b]
        assert len(rs)==int(wave["completed"])==len(group) and all(r["exit"]=="0" for r in ws)
        expected_calls = 0
        for ident, r in zip(plan["orders"][b], sorted(rs, key=lambda q:int(q["position"])), strict=True):
            c = group[ident]
            f = r["native_row"].split("|")
            assert r["id"] == ident and r["status"] == "ok" and int(r["worker"]) == int(r["position"])%k
            queue.validate(f,c["factors"],int(c["max_exponent"]),int(c["n_hex"],16),"tifa")
            expected_calls += int(f[7])
        assert int(wave["a4_calls"]) == expected_calls
        a4 += expected_calls
        fallbacks += int(wave["fallbacks"])
    summary = []
    for arm in FACTORS:
        for k in (1,2):
            elapsed = [times[arm,k,b] for b in range(4)]
            paired = [times[arm,1,b]/t for b,t in enumerate(elapsed) if t and times[arm,1,b]]
            summary.append(dict(arm=arm, workers=k, ok=sum(bool(t) for t in elapsed),
                inputs_s=median(len(group)*1e9/t for t in elapsed) if all(elapsed) else "NA",
                peak_sum_MiB=max(rss[arm,k,b] for b in range(4))/2**20,
                speedup=median(paired) if len(paired)==4 else "NA",
                speedup_min=min(paired) if len(paired)==4 else "NA",speedup_max=max(paired) if len(paired)==4 else "NA"))
    save_rows(HERE/"cross_batch_summary.tsv", summary)
    print(Counter(r["status"] for r in waves), a4, fallbacks)


if __name__ == "__main__":
    group, plan = prepare()
    if sys.argv[1] == "freeze":
        freeze(MANIFEST, plan)
    else:
        assert json.loads(MANIFEST.read_text()) == plan
        {"run": run, "analyze": analyze}[sys.argv[1]](group,plan)
