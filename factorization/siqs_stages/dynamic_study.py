"""Compare next-free FIFO and fixed four-way queues through identical live pipes."""
import argparse
from collections import Counter
from contextlib import ExitStack
import json
import math
import os
from pathlib import Path
import random
import selectors
import signal
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns,process_time_ns

from queue_study import A4,DRIVERS,HERE,PREVIOUS,RESIDUAL,RUST,freeze,read_rows,save_rows,sha,validate,wait_child

BATCHES=("mn","op")
POLICIES=("static","fifo")
ROUNDS=6
LIMIT=30
PINS=HERE/"dynamic_pins.json"
RAW=[HERE/name for name in ("dynamic_waves.tsv","dynamic_workers.tsv","dynamic_rows.tsv.gz")]


def design():
    source={"mn":HERE/"fresh_inputs.tsv.gz","op":HERE/"confirmation_inputs.tsv.gz"}
    cases={}
    orders={}
    schedules={}
    for batch in BATCHES:
        ids=[]
        for row in read_rows(source[batch]):
            panel,width,draw=row["id"].split("-")
            if int(draw)<4:
                assert panel in batch and row["id"] not in cases and row["bits"]==width
                cases[row["id"]]=row
                ids.append(row["id"])
        assert len(set(ids))==32
        orders[batch]=[]
        roster=[(a,p) for a in DRIVERS for p in POLICIES]
        random.Random(f"concurrent-pipes/{batch}/roster").shuffle(roster)
        schedules[batch]=[]
        for b in range(ROUNDS):
            order=sorted(ids)
            random.Random(f"concurrent-pipes/{batch}/{b}").shuffle(order)
            orders[batch].append(order)
            schedules[batch].append([list(roster[(b+i)%6]) for i in (0,1,5,2,4,3)])
        neighbors=Counter((tuple(x),tuple(y)) for seq in schedules[batch] for x,y in zip(seq,seq[1:]))
        assert len(neighbors)==30 and set(neighbors.values())=={1}
    orders["mn"]=json.loads((HERE/"queue_pins.json").read_text())["orders"]
    for batch in BATCHES:
        assert all(len(set(seq))==32 and all(i[0] in batch and i in cases for i in seq) for seq in orders[batch])
    assert len({r["n_hex"] for r in cases.values()})==64
    paths=[HERE/"dynamic_protocol.md",Path(__file__).resolve(),HERE/"queue_study.py",HERE/"queue_pins.json",
           HERE/"controls.py",HERE/"controls.json",HERE/"paired_build.json",PREVIOUS/"tifa_check.py",
           *source.values(),A4,RUST,RESIDUAL,*DRIVERS.values()]
    return cases,dict(orders=orders,schedules=schedules,limit_seconds=LIMIT,
                      sha256={str(p):sha(p) for p in paths})


def alarm(sig,frame):
    raise TimeoutError("30s whole-wave deadline")


def wave(cases,ids,batch,b,slot,arm,policy):
    index=dict(batch=batch,block=b,slot=slot,arm=arm,policy=policy)
    summary={**index,"status":"ok","wall_ns":0,"coordinator_cpu_ns":0,"worker_cpu_ns":0,
             "worker_peak_sum_bytes":0,"completed":0,"a4_calls":0,"fallbacks":0,"error":""}
    jobs=[]
    ws=[]
    old=signal.signal(signal.SIGALRM,alarm)
    start=perf_counter_ns()
    cpu_start=process_time_ns()

    def assign(w,pos):
        p=w["proc"]
        if pos>=len(jobs):
            p.stdin.close()
            return
        row=jobs[pos]
        assert w["job"] is None and row["status"]=="pending"
        row.update(status="sent",worker=w["i"],sent_ns=perf_counter_ns()-start)
        w["job"]=pos
        w["stats"]["jobs"]+=1
        data=(row["n_hex"]+"\n").encode()
        if p.stdin.write(data)!=len(data):
            raise OSError("incomplete input write")

    def receive(w,line):
        nonlocal next_fifo
        f=line.decode().split("\t")
        stats=w["stats"]
        if f[0]=="setup":
            assert not w["setup"] and len(f)==3
            w["setup"]=True
            stats.update(setup_ns=int(f[1]),setup_peak_bytes=int(f[2]))
        elif f[0]=="row":
            assert w["setup"] and w["job"] is not None and not w["rss"]
            pos=w["job"]
            row=jobs[pos]
            row.update(reply_ns=perf_counter_ns()-start,native_row="|".join(f))
            c=cases[row["id"]]
            n=int(c["n_hex"],16)
            validate(f,c["factors"],int(c["max_exponent"]),n,"tifa")
            assert math.prod(int(p,16)**int(e) for p,e in (v.split("^") for v in f[8].split(",")))==n
            row["status"]="ok"
            stats["completed"]+=1
            stats["a4_calls"]+=int(f[7])
            stats["fallbacks"]+=int(f[14])
            w["job"]=None
            if policy=="fifo":
                pos=next_fifo
                next_fifo+=1
            else:
                pos+=4
            assign(w,pos)
        elif f[0]=="rss":
            assert w["setup"] and w["job"] is None and w["proc"].stdin.closed and not w["rss"] and len(f)==2
            w["rss"]=True
            stats["native_peak_bytes"]=int(f[1])
        else:
            raise ValueError(f"unexpected native line {line[:100]!r}")

    try:
        with ExitStack() as files, selectors.DefaultSelector() as selector:
            try:
                signal.setitimer(signal.ITIMER_REAL,LIMIT)
                jobs=[{**index,"position":j,"id":ident,"n_hex":cases[ident]["n_hex"],"worker":"",
                       "status":"pending","sent_ns":"","reply_ns":"","native_row":""} for j,ident in enumerate(ids)]
                next_fifo=4
                for i in range(4):
                    err=files.enter_context(tempfile.TemporaryFile())
                    p=subprocess.Popen([DRIVERS[arm],"tifafull","1",RUST,A4],stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE,stderr=err,bufsize=0,
                        env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL),PROBE_ROTATION_SEED=str(15171+b)))
                    stats={**index,"worker":i,"jobs":0,"completed":0,"a4_calls":0,"fallbacks":0,
                           "setup_ns":"","setup_peak_bytes":"","native_peak_bytes":"","os_peak_bytes":"",
                           "user_cpu_ns":"","system_cpu_ns":"","exit":"","error":""}
                    w=dict(i=i,stats=stats,proc=p,stderr=err,buffer=b"",job=None,rusage=None,setup=False,rss=False)
                    ws.append(w)
                    selector.register(p.stdout,selectors.EVENT_READ,i)
                    assign(w,i)
                while selector.get_map():
                    ready=sorted(selector.select(),key=lambda event:event[0].data)
                    for key,_ in ready:
                        w=ws[key.data]
                        chunk=os.read(key.fd,16384)
                        if not chunk:
                            selector.unregister(key.fileobj)
                            assert w["rss"] and not w["buffer"]
                            continue
                        chunks=(w["buffer"]+chunk).split(b"\n")
                        w["buffer"]=chunks.pop()
                        for line in chunks:
                            receive(w,line)
                for w in ws:
                    w["rusage"]=wait_child(w["proc"])
                    assert w["proc"].returncode==0
                assert len(ws)==4 and all(row["status"]=="ok" for row in jobs)
            except TimeoutError as exc:
                summary.update(status="timeout",error=repr(exc))
            except (OSError,UnicodeError,ValueError,AssertionError,IndexError,subprocess.SubprocessError) as exc:
                summary.update(status="failure",error=repr(exc))
            finally:
                signal.setitimer(signal.ITIMER_REAL,0)
                for w in ws:
                    p=w["proc"]
                    if w["rusage"] is None:
                        w["rusage"]=wait_child(p,timeout=True)
                    if not p.stdin.closed:
                        p.stdin.close()
                    p.stdout.close()
                    w["stderr"].seek(0)
                    ru=w["rusage"]
                    s=w["stats"]
                    s.update(exit=p.returncode,user_cpu_ns=round(ru.ru_utime*1e9),system_cpu_ns=round(ru.ru_stime*1e9),
                             os_peak_bytes=ru.ru_maxrss*(1 if sys.platform=="darwin" else 1024),
                             error=w["stderr"].read(768).decode(errors="replace").replace("\n"," "))
                    summary["worker_cpu_ns"]+=s["user_cpu_ns"]+s["system_cpu_ns"]
                    summary["worker_peak_sum_bytes"]+=s["os_peak_bytes"]
                    for n in ("completed","a4_calls","fallbacks"):
                        summary[n]+=s[n]
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,old)
    summary["wall_ns"]=perf_counter_ns()-start
    summary["coordinator_cpu_ns"]=process_time_ns()-cpu_start
    if summary["wall_ns"]>=LIMIT*10**9 and summary["status"]=="ok":
        summary.update(status="timeout",error="finished after wave deadline")
    return summary,[w["stats"] for w in ws],jobs


def run(cases,protocol):
    if any(p.exists() for p in RAW):
        raise RuntimeError("raw measurements already exist")
    tables=[[],[],[]]
    for b in range(ROUNDS):
        selfirst=BATCHES if b%2==0 else BATCHES[::-1]
        for slot in range(6):
            for batch in selfirst:
                arm,policy=protocol["schedules"][batch][b][slot]
                w,workers,rows=wave(cases,protocol["orders"][batch][b],batch,b,slot,arm,policy)
                tables[0].append(w)
                tables[1].extend(workers)
                tables[2].extend(rows)
        for path,table in zip(RAW,tables):
            save_rows(path,table)
        print("block",b,Counter(x["status"] for x in tables[0] if x["block"]==b),flush=True)


def analyze(cases,protocol):
    waves,workers,rows=[read_rows(p) for p in RAW]
    assert len(waves)==72
    sums=[]
    ratios=[]
    for w in waves:
        batch=w["batch"]; block=int(w["block"]); slot=int(w["slot"])
        assert [w["arm"],w["policy"]]==protocol["schedules"][batch][block][slot]
        if w["status"]!="ok": continue
        key=lambda r: all(r[k]==w[k] for k in ("batch","block","slot","arm","policy"))
        sub=sorted((r for r in rows if key(r)),key=lambda r:int(r["position"]))
        subset=[r for r in workers if key(r)]
        assert len(sub)==32 and len(subset)==4
        assert [r["id"] for r in sub]==protocol["orders"][batch][block]
        assert [r["worker"] for r in sub[:4]]==list("0123")
        assert all(r["status"]=="ok" and r["n_hex"]==cases[r["id"]]["n_hex"] for r in sub)
        assert sum(int(r["os_peak_bytes"]) for r in subset)==int(w["worker_peak_sum_bytes"])
        assert sum(len(cases[r["id"]]["factors"].split(",")) for r in sub)==int(w["a4_calls"])
        if w["policy"]=="static":
            assert all(int(r["worker"])==i%4 for i,r in enumerate(sub))
        else:
            assert [int(r["position"]) for r in sorted(sub,key=lambda r:int(r["sent_ns"]))]==list(range(32))
        for i in range(4):
            shard=[r for r in sub if int(r["worker"])==i]
            assert all(int(r["sent_ns"])<=int(r["reply_ns"]) for r in shard)
            assert all(int(a["reply_ns"])<=int(b["sent_ns"]) for a,b in zip(shard,shard[1:]))
    for batch in BATCHES:
        for arm in DRIVERS:
            matched={}
            for policy in POLICIES:
                group=sorted((r for r in waves if (r["batch"],r["arm"],r["policy"])==(batch,arm,policy)),
                             key=lambda r:int(r["block"]))
                assert len(group)==6
                matched[policy]=[int(r["wall_ns"])/1e6 if r["status"]=="ok" else None for r in group]
                t=median(matched[policy]) if None not in matched[policy] else None
                sums.append(dict(batch=batch,arm=arm,policy=policy,valid=sum(r["status"]=="ok" for r in group),
                    median_wall_ms=t if t else "NA",input_rate=32000/t if t else "NA",
                    median_worker_cpu_ms=median(int(r["worker_cpu_ns"])/1e6 for r in group),
                    median_coordinator_cpu_ms=median(int(r["coordinator_cpu_ns"])/1e6 for r in group),
                    largest_sum_worker_MiB=max(int(r["worker_peak_sum_bytes"]) for r in group)/1048576,
                    fallbacks=sum(int(r["fallbacks"]) for r in group)))
            vals=[a/b if a and b else None for a,b in zip(matched["static"],matched["fifo"])]
            ratios.append(dict(batch=batch,arm=arm,**{f"block{i}":v if v else "NA" for i,v in enumerate(vals)},
                         median=median(vals) if None not in vals else "NA",min=min(vals) if None not in vals else "NA",
                         max=max(vals) if None not in vals else "NA",fifo_wins=sum(v>1 for v in vals if v)))
    save_rows(HERE/"dynamic_summary.tsv",sums)
    save_rows(HERE/"dynamic_ratios.tsv",ratios)
    print(Counter(w["status"] for w in waves),len(rows),"jobs,",sum(int(w["a4_calls"]) for w in waves),"A4")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","run","analyze"))
    action=p.parse_args().action
    cases,protocol=design()
    if action=="freeze":
        freeze(PINS,protocol)
    else:
        assert json.loads(PINS.read_text())==protocol
        (run if action=="run" else analyze)(cases,protocol)
