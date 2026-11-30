"""Run the prespecified full factorization comparison and verify every output."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import random
import subprocess
import time

HERE = Path(__file__).resolve().parent
BUILD = Path("/private/tmp/smooth-adaptive")
A4 = Path("/private/tmp/pairproof-a4-01/liba4pair.dylib")
REFS = {f"r{i}":name for i,name in enumerate(("word","cube","square","carry","trial","",
        "tree","remove","trial-range","support","parallel-square","parallel-carry")) if name}
NAMES = {**REFS,"f5":"FLINT full","k0":"primorial","k1":"packed support","k2":"router",
         "k3":"low quotient","k4":"interval quotient"}
FILES = {"kernel":BUILD/"libsa_kernel.dylib","ref":BUILD/"libsa_ref.dylib",
         "driver":BUILD/"driver","A4":A4}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_rows(path):
    with (gzip.open(path, "rt") if path.suffix==".gz" else path.open()) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def save_rows(path, rows):
    out = io.StringIO()
    w = csv.DictWriter(out,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    blob = out.getvalue().encode()
    path.write_bytes(gzip.compress(blob,mtime=0) if path.suffix==".gz" else blob)


def freeze(path, data):
    blob = (json.dumps(data,sort_keys=True,indent=2)+"\n").encode()
    if path.exists() and path.read_bytes()!=blob:
        raise ValueError(f"changed frozen data: {path}")
    path.write_bytes(blob)


def canon(encoded):
    pairs = [tuple(token.split("^")) for token in encoded.rstrip(",").split(",") if token]
    result = sorted((int(a,16),int(b)) for a,b in pairs)
    if len({p for p,_ in result}) != len(result) or any(p<2 or e<1 for p,e in result):
        raise ValueError("invalid returned factor list")
    return ",".join(f"{p:x}^{e}" for p,e in result)


def build_driver():
    BUILD.mkdir(exist_ok=True,parents=True)
    cmd = ["clang","-O3","-std=c11","-fno-vectorize","-fno-slp-vectorize","-Wall","-Wextra",
           "-Werror","-I/opt/homebrew/opt/gmp/include","-L/opt/homebrew/opt/gmp/lib",
           str(HERE/"driver.c"),"-lgmp","-o",str(FILES["driver"])]
    subprocess.run(cmd,check=True)
    if sha(A4.read_bytes())!="53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae":
        raise ValueError("different A4 implementation")
    evidence = {"compile":cmd,"sha256":{name:sha(path.read_bytes()) for name,path in FILES.items()}}
    for name in ("driver.c","study.py","analysis.py","panel.py","protocol.md","ref_build.json",
                 "ref_check.json","kernel_build.json","kernel_check.json","kernel.rs","interval.rs",
                 "discovery_inputs.tsv.gz","confirmation_inputs.tsv.gz"):
        evidence["sha256"][name]=sha((HERE/name).read_bytes())
    freeze(HERE/"measurement_pins.json",evidence)


def run(panel):
    pins = json.loads((HERE/"measurement_pins.json").read_text())
    if any(sha(FILES.get(name,HERE/name).read_bytes())!=digest for name,digest in pins["sha256"].items()):
        raise ValueError("source/binary/input pins differ")
    cases = read_rows(HERE/f"{panel}_inputs.tsv.gz")
    if panel=="discovery":
        arms = {str(w):[k for k in NAMES if w==2 or k not in ("r10","r11")] for w in (1,2)}
    else:
        arms=json.loads((HERE/"selection.json").read_text())["confirmation"]
    ledgers, blocks = [], []
    for rep in range(5):
        jobs=[(cap,arm) for cap in (1,2) for arm in arms[str(cap)]]
        rng=random.Random(f"valuation-jobs/{panel}/{rep}")
        rng.shuffle(jobs)
        warm=[r for r in cases if r["role"]=="warm"]
        formal=[r for r in cases if r["role"]=="formal"]
        rng.shuffle(warm)
        rng.shuffle(formal)
        order=[*warm,*formal]
        stream="".join(r["n_hex"]+"\n" for r in order)
        for cap,arm in jobs:
            cmd=[str(FILES[k]) for k in ("driver","kernel","ref","A4")]+[arm[0],arm[1:],str(cap)]
            start=time.monotonic_ns()
            proc=subprocess.run(cmd,input=stream,text=True,capture_output=True,timeout=180)
            outer=time.monotonic_ns()-start
            if proc.returncode:
                raise RuntimeError(f"{panel}/{rep}/{cap}/{arm} exited {proc.returncode} after "
                                   f"{len(proc.stdout.splitlines())} records: {proc.stderr[:300]}")
            setup,*lines,end=proc.stdout.splitlines()
            name,s,entry,srss=setup.split("\t")
            final,rss=end.split("\t")
            assert name=="setup" and final=="rss" and len(lines)==len(order)
            for r,line in zip(order,lines):
                wall,cpu,core,a4,fb,checks,rejects,vec=line.split("\t")
                act=canon(vec); expected=r["factors"]
                assert act==expected,(arm,r["id"],act,expected)
                want=(r["family"]=="composite-tail" and arm!="f5")
                assert int(rejects)==int(want) and int(checks)==1+act.count(",")+int(want)
                assert int(wall)>=int(core)+int(a4)+int(fb) and min(map(int,(a4,core)))>0
                ledgers.append(dict(id=r["id"],role=r["role"],rep=rep,workers=cap,arm=arm,wall_ns=wall,
                    cpu_ns=cpu,extract_ns=core,a4_ns=a4,fallback_ns=fb,a4_calls=checks,
                    composite_rejections=rejects,output_sha256=sha(act.encode())))
            blocks.append(dict(rep=rep,workers=cap,arm=arm,returned=len(lines),setup_ns=s,
                entry_rss_bytes=entry,setup_rss_bytes=srss,peak_rss_bytes=rss,block_ns=outer))
        print(panel,rep+1,"of 5 rotations complete",flush=True)
    save_rows(HERE/f"{panel}_calls.tsv.gz",ledgers)
    save_rows(HERE/f"{panel}_blocks.tsv",blocks)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","discovery","confirmation"))
    arg=parser.parse_args()
    if arg.action=="build": build_driver()
    else: run(arg.action)
