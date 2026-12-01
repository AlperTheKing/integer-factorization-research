"""Measure matched fresh-process high-water marks on the 24 fixed labelled fixtures."""
import argparse
import csv
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys

from bench import Api, ARMS, FIXTURES, HERE, bind, measure


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


class Control:
    def __init__(self, labels):
        self.labels = labels

    def extract(self, idx, _partial):
        return self.labels[idx].copy()

    def close(self):
        pass


def child(name, library, a4_path):
    with FIXTURES.open() as f:
        rows = list(csv.DictReader(f,delimiter="\t"))
    labels = [[int(r[key]) for key in ("p0","p1","p2","p3") if r[key]] for r in rows]
    inputs = [int(r["n"]) for r in rows]
    warm = [next(i for i,ps in enumerate(labels) if len(ps)==k) for k in (3,4)]
    a4 = bind(c.CDLL(str(a4_path.resolve())),"a4pair_verdict",[c.c_uint64,c.c_uint64],c.c_int)
    for i in warm:
        for p in labels[i]:
            if a4(p >> 64,p & (2**64-1)) not in (1,2):
                raise ValueError("A4 warm-up failed")
    baseline = rss()
    api = Control(labels) if name == "control" else Api(library)
    initialized = rss()

    def check_one(i):
        values, vs, _, ok, _, _ = measure(api,name,i,inputs[i],a4)
        if not ok or values != labels[i] or not all(v in (1,2) for v in vs):
            raise ValueError(("bad memory run",name,i))

    try:
        for i in warm:
            check_one(i)
        warmed = rss()
        for i in range(len(inputs)):
            check_one(i)
        panel = rss()
    finally:
        api.close()
    print(json.dumps({"baseline":baseline,"initialized":initialized,"warmed":warmed,
                      "panel_peak":panel,"closed":rss(),"inputs":len(inputs)}))


def main():
    if sys.platform != "darwin":
        raise SystemExit("Darwin RSS units required")
    if sys.argv[1:2] == ["worker"]:
        child(sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("build","retained","a4"):
        parser.add_argument("--"+arg,type=Path,required=True)
    args = parser.parse_args()
    hashes = json.loads((HERE/"build.json").read_text())["sha256"]
    paths = {arm: args.build/(arm+".dylib") for arm in ARMS if arm!="first_vo"}
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    if digest(FIXTURES)!=hashes["inputs.tsv"] or any(digest(p)!=hashes[p.name] for p in paths.values()):
        raise ValueError("reference input/library hashes differ")
    if digest(args.a4)!="53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae":
        raise ValueError("A4 library differs")
    retained_hashes = json.loads((HERE.parent/"retained"/"build.json").read_text())["sha256"]
    if digest(args.retained)!=retained_hashes["retained.dylib"]:
        raise ValueError("retained implementation differs")
    paths.update(retained=args.retained,control=args.a4)
    names = tuple(paths)
    with (HERE/"memory.tsv").open("w",newline="") as out:
        fields = ("rep","arm","inputs","baseline","initialized","warmed","panel_peak","closed",
                  "whole_process_peak","panel_growth","library_sha256")
        w = csv.DictWriter(out,fieldnames=fields,delimiter="\t",lineterminator="\n")
        w.writeheader()
        for rep, order in enumerate((names,names[::-1]),1):
            for arm in order:
                command = [sys.executable,"-B",str(Path(__file__).resolve()),"worker",arm,str(paths[arm]),str(args.a4)]
                with subprocess.Popen(command,stdout=subprocess.PIPE,text=True) as proc:
                    stdout = proc.stdout.read()
                    _,status,usage = os.wait4(proc.pid,0)
                    proc.returncode = os.waitstatus_to_exitcode(status)
                    if proc.returncode:
                        raise subprocess.CalledProcessError(proc.returncode,command)
                row = json.loads(stdout)
                peaks = [row[k] for k in ("baseline","initialized","warmed","panel_peak","closed")]
                if peaks != sorted(peaks) or usage.ru_maxrss < peaks[-1]:
                    raise ValueError(("nonmonotone peak",row,usage.ru_maxrss))
                w.writerow(dict(row,rep=rep,arm=arm,whole_process_peak=usage.ru_maxrss,
                                panel_growth=row["panel_peak"]-row["baseline"],library_sha256=digest(paths[arm])))


if __name__ == "__main__":
    main()
