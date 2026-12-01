"""Interleave one-worker calls on the fixed 200-bit archived and fresh fixtures."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import random
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ARMS = ("vo", "wide", "dlp", "msiqs")
ORDERS = [(0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1)]
BASE = "idx p q a4_p a4_q fallback extraction_ns complete_ns".split()
COUNTS = "families polys cands surv_cands full_rels lp1_rels lp2_rels lp2_splits lp_cycles deps_tested".split()

class Worker:
    def __init__(self, binary, arm):
        self.arm = arm
        self.stderr = tempfile.TemporaryFile(mode="w+t")
        self.process = subprocess.Popen([binary, arm], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=self.stderr, text=True, bufsize=1)

    def call(self, index, purpose):
        self.process.stdin.write(f"{index} {purpose}\n")
        self.process.stdin.flush()
        fields = self.process.stdout.readline().rstrip("\n").split("\t")
        if len(fields) != len(BASE)+len(COUNTS) or fields[0] != str(index):
            self.stderr.seek(0)
            raise RuntimeError((self.arm,index,fields,self.stderr.read()))
        return fields

    def finish(self):
        self.process.stdin.close()
        status = self.process.wait()
        self.stderr.seek(0)
        log = self.stderr.read()
        self.stderr.close()
        if status:
            raise RuntimeError((self.arm,status,log))
        def value(label):
            match = re.search(r"^\s*([0-9]+)\s+"+label+"$", log, re.M)
            return int(match[1]) if match else None
        rss = value("maximum resident set size")
        if not rss: raise ValueError(log)
        return {"arm":self.arm,"max_rss_bytes":rss}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode",choices=("pilot","work","time"))
    ap.add_argument("binary", type=Path)
    args = ap.parse_args()
    with (HERE.parent/"inputs.tsv").open() as f:
        fixtures = list(csv.DictReader(f,delimiter="\t"))
    selected = range(3) if args.mode == "pilot" else range(16)
    repeats = 3 if args.mode == "time" else 1
    purpose = "time" if args.mode == "time" else "work"
    services = {}
    try:
        for arm in ARMS:
            services[arm] = Worker(args.binary.resolve(), arm)
            services[arm].call(16, purpose)
        with gzip.open(HERE/(args.mode+".tsv.gz"),"wt") as f:
            writer = csv.writer(f,delimiter="\t",lineterminator="\n")
            writer.writerow(["rep","slot","arm","split",*BASE,*COUNTS])
            for rep in range(repeats):
                indexes = list(selected)
                random.Random(2007591+rep).shuffle(indexes)
                for i in indexes:
                    for slot,j in enumerate(ORDERS[(i+rep)%len(ARMS)]):
                        arm = ARMS[j]
                        row = services[arm].call(i,purpose)
                        fixture = fixtures[i]
                        if (row[1],row[2]) != (fixture["p"],fixture["q"]): raise ValueError(row)
                        writer.writerow([rep,slot,arm,fixture["split"],*row])
                        if args.mode == "pilot":
                            print(arm,i,f"{int(row[7])/1e6:.0f} ms",flush=True)
                    f.flush()
                print(args.mode, "completed pass",rep+1,flush=True)
    finally:
        memory = [service.finish() for service in services.values()]
        (HERE/(args.mode+"_rss.json")).write_text(json.dumps(memory,indent=2)+"\n")

if __name__=="__main__":
    main()
