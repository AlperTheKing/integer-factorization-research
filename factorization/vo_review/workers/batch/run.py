"""Compare the published, fixture-only services on the same 18 verified inputs."""
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import selectors
import subprocess
import tempfile
import time
from collections import deque

HERE = Path(__file__).resolve().parent
TRANSFER = HERE.parents[1] / "family_order/transfer"
NAMES = ("scalar_q8", "native_q8", "root_cache")
FIELDS = "driver_mode n p q wall_ns cpu_ns p_status q_status factor_ns a4_ns".split()


def load():
    root = Path(os.environ.get("FAMILY_BUILDS", "/private/tmp"))
    prior = json.loads((TRANSFER / "pins.json").read_text())
    runner = root / "qs-early-square-runner/runner"
    a4 = Path(os.environ.get("A4PAIR_LIB", str(root/"pairproof-a4-01/liba4pair.dylib")))
    transfer_build = Path(os.environ.get("FAMILY_TRANSFER_BUILD",str(root/"family-order-transfer-fixture")))
    providers = {a:transfer_build/a for a in NAMES[:2]}
    providers["root_cache"] = root/"qs-family-roots/q9"
    paths = {"runner":runner,"A4":a4,"inputs":TRANSFER/"inputs.tsv"}
    for a,d in providers.items():
        paths.update({a+"/"+p.name:p for p in d.glob("*.dylib")})
        assert a+"/retained.dylib" in paths
    for key,path in paths.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest()==prior[key],key
    with (TRANSFER/"inputs.tsv").open() as f:
        fixtures = list(csv.DictReader(f,delimiter="\t"))
    assert len({r["n_hex"] for r in fixtures})==len(fixtures)==24
    return runner,a4,providers,fixtures


def configs():
    return [(a,s,1) for a in NAMES for s in ("one","static","dynamic")] + [("root_cache","one",2)]


class Child:
    def __init__(self,runner,a4,provider,cap):
        self.stderr=tempfile.TemporaryFile()
        self.p=subprocess.Popen([runner,f"retained{cap}"],stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE,stderr=self.stderr,
                                env={**os.environ,"PAIRPROOF_REFERENCES":str(provider),
                                     "A4PAIR_LIB":str(a4),"OMP_NUM_THREADS":"1"})
        self.cap=cap
        self.pending=None
        self.closed=False

    def request(self,row):
        assert self.pending is None
        self.pending=row
        self.p.stdin.write(row["n_hex"].encode()+b"\n")
        self.p.stdin.flush()

    def reply(self):
        fields=self.p.stdout.readline().decode().split()
        received=time.perf_counter_ns()
        if len(fields)!=len(FIELDS):
            raise RuntimeError(f"unexpected worker output {fields}")
        r=dict(zip(FIELDS,fields))
        f=self.pending
        assert r["driver_mode"]==f"retained{self.cap}"
        assert (r["n"],r["p"],r["q"])==(f["n_hex"],f["p_hex"],f["q_hex"])
        assert int(r["p"],16)*int(r["q"],16)==int(r["n"],16)
        assert {r["p_status"],r["q_status"]}<={"1","2"}
        for k in ("wall_ns","cpu_ns","a4_ns","factor_ns"):
            r[k]=int(r[k])
            assert r[k]>0
        assert r["wall_ns"]>=r["factor_ns"]+r["a4_ns"]
        self.pending=None
        return {**r,"seed":f["seed"],"index":int(f["index"]),"bits":int(f["bits"])},received

    def close(self,abort=False):
        if self.closed: return
        if abort: self.p.kill()
        self.p.stdin.close()
        _,code,usage=os.wait4(self.p.pid,0)
        self.closed=True
        self.p.returncode=os.waitstatus_to_exitcode(code)
        self.p.stdout.close()
        self.stderr.seek(0)
        diag=self.stderr.read().decode(errors="replace").strip()
        self.stderr.close()
        if not abort and self.p.returncode:
            raise RuntimeError(f"worker failed {self.p.returncode}: {diag}")
        return dict(peak_rss_bytes=usage.ru_maxrss,total_cpu_s=usage.ru_utime+usage.ru_stime,
                    diagnostic=diag,exitcode=self.p.returncode)


def execute(runner,a4,provider,config,rotation,slots,warm):
    arm,mode,cap=config
    count=1 if mode=="one" else 2
    block=dict(arm=arm,mode=mode,cap=cap,processes=count,rotation=rotation)
    workers,records=[],[]
    with selectors.DefaultSelector() as selector:
        def ready():
            events=selector.select(45)
            if not events: raise TimeoutError(block)
            return sorted(key.data for key,_ in events)
        try:
            start=time.perf_counter_ns()
            for i in range(count):
                child=Child(runner,a4,provider,cap)
                workers.append(child)
                selector.register(child.p.stdout,selectors.EVENT_READ,i)
                child.request(warm)
            warmed=set()
            while len(warmed)<count:
                for i in ready():
                    assert i not in warmed
                    row,_=workers[i].reply()
                    records.append(dict(**block,group="warm",child=i,dispatch=-1,**row))
                    warmed.add(i)
            queues=([deque(slots[i::count]) for i in range(count)] if mode=="static"
                    else [deque(slots)]*count)
            rank={r["n_hex"]:i for i,r in enumerate(slots)}
            started=time.perf_counter_ns()
            for i,child in enumerate(workers): child.request(queues[i].popleft())
            done=0
            while done<len(slots):
                for i in ready():
                    row,last=workers[i].reply()
                    records.append(dict(**block,group="balanced",child=i,dispatch=rank[row["n"]],**row))
                    done+=1
                    if queues[i]:workers[i].request(queues[i].popleft())
            usage=[child.close() for child in workers]
            if any(c["diagnostic"] for c in usage):
                print("Worker diagnostics",block,usage,flush=True)
            return {**block,"warm_setup_ns":started-start,"batch_ns":last-started,
                    "service_cpu_ns":sum(r["cpu_ns"] for r in records if r["group"]=="balanced"),
                    "rss_sum_bytes":sum(c["peak_rss_bytes"] for c in usage),
                    "child_usage":usage,"rows":records}
        finally:
            for child in workers:
                if not child.closed:
                    child.close(abort=True)


def dump(receipts):
    dest=HERE/"receipts.jsonl.gz"
    with tempfile.NamedTemporaryFile(dir=HERE,delete=False) as f:
        with gzip.GzipFile(filename="",fileobj=f,mode="wb",mtime=0) as z:
            for b in receipts:z.write((json.dumps(b,separators=(",",":"))+"\n").encode())
        location=f.name
    Path(location).replace(dest)


def main():
    runner,a4,providers,fixtures=load()
    cases=[r for r in fixtures if r["group"]=="balanced"]
    warms=[r for r in fixtures if r["group"]=="warm"]
    assert len(cases)==18 and len(warms)==6
    receipts=[]
    for rotation in range(3):
        order=list(cases)
        random.Random(f"transfer-batch/jobs/{rotation}").shuffle(order)
        arms=configs()
        random.Random(f"transfer-batch/services/{rotation}").shuffle(arms)
        for conf in arms:
            receipt=execute(runner,a4,providers[conf[0]],conf,rotation,order,warms[2*rotation])
            receipts.append(receipt)
            dump(receipts)
            print(f"{len(receipts)}/30 {conf} {receipt['batch_ns']/1e9:.3f}s",flush=True)


if __name__=="__main__":
    main()
