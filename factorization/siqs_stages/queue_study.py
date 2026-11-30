"""Cold-start throughput of complete single-thread factorization processes."""
import argparse
from collections import Counter
from contextlib import ExitStack
import json
import math
import os
from pathlib import Path
import random
import signal
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns, process_time_ns

from controls import HERE, PREVIOUS, RETAINED, STOCK, sha
sys.path.insert(0, str(PREVIOUS))
from tifa_run import A4, RESIDUAL, RUST, freeze, read_rows, save_rows, validate

DRIVERS = {"stock":STOCK,"retained":RETAINED,"paired":STOCK.parent/"paired/tifafull"}
LIMIT = 30
BLOCKS = 6
PINS = HERE/"queue_pins.json"
WAVES = HERE/"queue_waves.tsv"
WORKERS = HERE/"queue_workers.tsv"
ROWS = HERE/"queue_rows.tsv.gz"


def make_design():
    population = read_rows(HERE/"fresh_inputs.tsv.gz")
    cases = {c["id"]:c for c in population if int(c["id"].split("-")[-1]) < 4}
    assert len(cases)==len({c["n_hex"] for c in cases.values()})==32
    assert set(Counter((c["panel"],c["bits"]) for c in cases.values()).values())=={4}
    orders = []
    roster = [(name,w) for name in DRIVERS for w in (1,4)]
    random.Random("batch-williams-roster/v1").shuffle(roster)
    schedule = []
    for b in range(BLOCKS):
        order = sorted(cases)
        random.Random(f"batch-worker-queue/v1/{b}").shuffle(order)
        orders.append(order)
        schedule.append([list(roster[(b+i)%6]) for i in (0,1,5,2,4,3)])
    neighbor = Counter((tuple(x),tuple(y)) for seq in schedule for x,y in zip(seq,seq[1:]))
    assert len(neighbor)==30 and set(neighbor.values())=={1}
    assert all(len(set(tuple(seq[j]) for seq in schedule))==6 for j in range(6))
    paths = [Path(__file__).resolve(), HERE/"queue_protocol.md", HERE/"controls.py", HERE/"controls.json",
             HERE/"paired_build.json", HERE/"fresh_inputs.tsv.gz", HERE/"population.json",
             PREVIOUS/"tifa_check.py", A4,RESIDUAL,RUST,*DRIVERS.values()]
    design = dict(orders=orders,schedule=schedule,limit_seconds=LIMIT,
                  sha256={str(p):sha(p) for p in paths})
    return cases,design


def wait_child(p, timeout=False):
    if timeout and p.returncode is None:
        try:
            os.kill(p.pid,signal.SIGKILL)
        except ProcessLookupError:
            pass
    _, status, resource = os.wait4(p.pid,0)
    p.returncode = os.waitstatus_to_exitcode(status)
    return resource


def alarm(_sig, _frame):
    raise TimeoutError("whole wave reached its deadline")


def run_wave(cases,ids,block,slot,arm,workers):
    index = dict(block=block,slot=slot,arm=arm,workers=workers)
    wave = {**index,"status":"ok","wall_ns":0,"coordinator_cpu_ns":0,"worker_cpu_ns":0,
            "worker_peak_sum_bytes":0,"completed":0,"a4_calls":0,"fallbacks":0,"error":""}
    observed_workers = []
    observed_rows = []
    errors = []
    previous_handler = signal.signal(signal.SIGALRM,alarm)
    start = perf_counter_ns()
    start_cpu = process_time_ns()
    contexts = []
    try:
        with ExitStack() as files:
            try:
                signal.setitimer(signal.ITIMER_REAL,LIMIT)
                for worker in range(workers):
                    assigned = ids[worker::workers]
                    fin,fout,ferr = [files.enter_context(tempfile.TemporaryFile()) for _ in range(3)]
                    for ident in assigned:
                        fin.write((cases[ident]["n_hex"]+"\n").encode())
                    fin.seek(0)
                    p = subprocess.Popen([DRIVERS[arm],"tifafull","1",RUST,A4],stdin=fin,stdout=fout,stderr=ferr,
                        env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL),PROBE_ROTATION_SEED=str(15171+block)))
                    contexts.append([p,fout,ferr,assigned,None])
                for ctx in contexts:
                    ctx[4] = wait_child(ctx[0])
            except TimeoutError:
                wave["status"]="timeout"
                errors.append("30s whole-wave limit")
            except (OSError,subprocess.SubprocessError) as exc:
                wave["status"]="failure"
                errors.append(repr(exc))
            finally:
                signal.setitimer(signal.ITIMER_REAL,0)
                for ctx in contexts:
                    if ctx[4] is None:
                        ctx[4] = wait_child(ctx[0],timeout=True)
            for worker,(p,out,err,assigned,rusage) in enumerate(contexts):
                out.seek(0)
                lines = out.read().decode(errors="replace").splitlines()
                err.seek(0)
                stderr = err.read(1024).decode(errors="replace").replace("\n"," ")
                split = [line.split("\t") for line in lines]
                setup = split[0] if split and split[0][0]=="setup" else []
                terminal = split[-1] if split and split[-1][0]=="rss" else []
                replies = [fields for fields in split if fields[0]=="row"]
                ru_bytes = rusage.ru_maxrss * (1 if sys.platform=="darwin" else 1024)
                record = {**index,"worker":worker,"assigned":len(assigned),"completed":0,"exit":p.returncode,
                          "setup_ns":int(setup[1]) if len(setup)==3 else "",
                          "setup_peak_bytes":int(setup[2]) if len(setup)==3 else "",
                          "native_peak_bytes":int(terminal[1]) if len(terminal)==2 else "",
                          "os_peak_bytes":ru_bytes,"user_cpu_ns":round(rusage.ru_utime*1e9),
                          "system_cpu_ns":round(rusage.ru_stime*1e9),"stderr":stderr}
                observed_workers.append(record)
                wave["worker_cpu_ns"] += record["user_cpu_ns"]+record["system_cpu_ns"]
                wave["worker_peak_sum_bytes"] += ru_bytes
                if p.returncode or len(replies)!=len(assigned) or not setup or not terminal or len(lines)!=len(assigned)+2:
                    errors.append(f"worker {worker} exit {p.returncode}, {len(replies)} replies, stderr {stderr}")
                for pos,ident in enumerate(assigned):
                    row = replies[pos] if pos<len(replies) else []
                    c = cases[ident]
                    status = "missing"
                    if row:
                        try:
                            n = int(c["n_hex"],16)
                            validate(row,c["factors"],int(c["max_exponent"]),n,"tifa")
                            pairs = [item.split("^") for item in row[8].split(",")]
                            assert math.prod(int(p,16)**int(e) for p,e in pairs)==n
                            status="ok"
                            wave["a4_calls"] += int(row[7])
                            wave["fallbacks"] += int(row[14])
                            wave["completed"] += 1
                            record["completed"] += 1
                        except (ValueError,IndexError,AssertionError) as exc:
                            status="invalid"
                            errors.append(f"{ident} invalid reply {exc!r}")
                    observed_rows.append({**index,"worker":worker,"position":worker+pos*workers,
                                          "id":ident,"n_hex":c["n_hex"],"status":status,"native_row":"|".join(row)})
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,previous_handler)
    wave["wall_ns"] = perf_counter_ns()-start
    wave["coordinator_cpu_ns"] = process_time_ns()-start_cpu
    if wave["wall_ns"]>=LIMIT*10**9 and wave["status"]=="ok":
        wave["status"]="timeout"
        errors.append("validation completed after deadline")
    if errors and wave["status"]=="ok":
        wave["status"]="failure"
    wave["error"]=" | ".join(errors)
    return wave,observed_workers,observed_rows


def run(cases,design):
    if any(p.exists() for p in (WAVES,WORKERS,ROWS)):
        raise RuntimeError("existing raw throughput results")
    waves, workers, rows = [],[],[]
    for b,seq in enumerate(design["schedule"]):
        for slot,(arm,count) in enumerate(seq):
            wave,w,r = run_wave(cases,design["orders"][b],b,slot,arm,count)
            waves.append(wave); workers.extend(w); rows.extend(r)
        save_rows(WAVES,waves)
        save_rows(WORKERS,workers)
        save_rows(ROWS,rows)
        print("block",b,Counter(x["status"] for x in waves if x["block"]==b),flush=True)


def analyze(cases,design):
    waves,workers,rows = [read_rows(p) for p in (WAVES,WORKERS,ROWS)]
    assert len(waves)==36
    times = {}
    aggregates = []
    for wave in waves:
        b,slot,count = map(int,(wave["block"],wave["slot"],wave["workers"]))
        arm = wave["arm"]
        assert design["schedule"][b][slot]==[arm,count]
        ws = [r for r in workers if r["block"]==str(b) and r["slot"]==str(slot)]
        rs = [r for r in rows if r["block"]==str(b) and r["slot"]==str(slot)]
        if wave["status"]=="ok":
            assert len(ws)==count and len(rs)==32 and all(r["status"]=="ok" for r in rs)
            assert [r["id"] for r in sorted(rs,key=lambda r:int(r["position"]))]==design["orders"][b]
            assert all(r["n_hex"]==cases[r["id"]]["n_hex"] for r in rs)
            assert int(wave["a4_calls"])==sum(len(cases[r["id"]]["factors"].split(",")) for r in rs)
            assert all(int(r["worker"])==int(r["position"])%count for r in rs)
            assert sum(int(r["os_peak_bytes"]) for r in ws)==int(wave["worker_peak_sum_bytes"])
        times[arm,count,b] = int(wave["wall_ns"])/1e6 if wave["status"]=="ok" else None
    for arm in DRIVERS:
        for w in (1,4):
            group = [r for r in waves if r["arm"]==arm and int(r["workers"])==w]
            values = [times[arm,w,b] for b in range(BLOCKS)]
            t = median(values) if None not in values else None
            aggregates.append(dict(arm=arm,workers=w,blocks=6,valid=sum(v is not None for v in values),
                median_wall_ms=t if t else "NA",inputs_per_second=32000/t if t else "NA",
                median_worker_cpu_ms=median(int(r["worker_cpu_ns"])/1e6 for r in group),
                median_coordinator_cpu_ms=median(int(r["coordinator_cpu_ns"])/1e6 for r in group),
                max_worker_peak_sum_MiB=max(int(r["worker_peak_sum_bytes"]) for r in group)/1048576,
                fallbacks=sum(int(r["fallbacks"]) for r in group)))
    ratios = []
    pairs = [((a,1),(a,4)) for a in DRIVERS]
    pairs += [((a,w),(b,w)) for w in (1,4) for a,b in (("stock","paired"),("stock","retained"),("retained","paired"))]
    for left,right in pairs:
        measured = [(times[left+(b,)],times[right+(b,)]) for b in range(BLOCKS)]
        vals = [a/b if a and b else None for a,b in measured]
        ratios.append(dict(left=f"{left[0]}-{left[1]}",right=f"{right[0]}-{right[1]}",
                           **{f"block{b}":v if v else "NA" for b,v in enumerate(vals)},
                           median=median(vals) if None not in vals else "NA",
                           min=min(vals) if None not in vals else "NA",max=max(vals) if None not in vals else "NA"))
    save_rows(HERE/"queue_summary.tsv",aggregates)
    save_rows(HERE/"queue_ratios.tsv",ratios)
    print(Counter(r["status"] for r in waves),len(rows),"requests")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","run","analyze"))
    action = parser.parse_args().action
    cases,design = make_design()
    if action=="freeze":
        freeze(PINS,design)
    else:
        assert json.loads(PINS.read_text())==design
        if action=="run":
            run(cases,design)
        else:
            analyze(cases,design)
