"""Capture separately instrumented serial and cooperative runs on the fixed panel."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TRANSFER = HERE.parents[1]/"family_order/transfer"
sys.path.insert(0,str(HERE.parents[2]/"reference104/early_square"))
from confirm import A4, parse


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("builds",type=Path)
    parser.add_argument("runner",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--work-output",type=Path,default=HERE/"work.tsv")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    builds = json.loads((HERE/"build.json").read_text())
    pins = json.loads((TRANSFER/"pins.json").read_text())
    assert fingerprint(args.runner)==pins["runner"] and fingerprint(A4)==pins["A4"]
    panel_path=TRANSFER/"inputs.tsv"
    assert fingerprint(panel_path)==builds["inputs"]
    with panel_path.open() as f:
        panel = list(csv.DictReader(f,delimiter="\t"))
    for cap,mode in ((1,"stock-audit"),(2,"audit")):
        directory = args.builds/mode
        assert fingerprint(directory/"retained.dylib")==builds["builds"][mode]
        # A failed cooperative fallback can emit serial observer files. Keep the
        # pristine serial evidence isolated and only promote validated ledgers.
        with tempfile.TemporaryDirectory(dir=args.out) as scratch:
            env = dict(os.environ,PAIRPROOF_REFERENCES=str(directory),A4PAIR_LIB=str(A4),
                       VO_CHECK_DIR=scratch,OMP_NUM_THREADS="1")
            for idx,row in enumerate(panel):
                run = subprocess.run([args.runner,f"retained{cap}"],input=row["n_hex"]+"\n",
                                     env=env,timeout=30,text=True,capture_output=True,check=True)
                b = dict(repeat=0,bits=int(row["bits"]),workers=cap,arm=mode)
                valid,fail = parse(b,[row],run.stdout.splitlines())
                assert not run.stderr and not fail and len(valid)==1,(idx,mode,run.stderr,fail)
            for item in Path(scratch).iterdir():
                item.replace(args.out/item.name)
    results=[]
    for idx,row in enumerate(panel):
        counts=[]
        for role in (0,1,2):
            with (args.out/f"{idx:02d}-role{role}-work.tsv").open() as f:
                work, = csv.DictReader(f,delimiter="\t")
                counts.append(int(work["polys"]))
        serial,caller,helper=counts
        assert caller>0 and helper>0 and caller+helper>=serial
        results.append(dict(fixture=idx,bits=row["bits"],group=row["group"],serial=serial,
                            caller=caller,helper=helper,extra=caller+helper-serial))
    with args.work_output.open("w") as f:
        writer=csv.DictWriter(f,results[0],delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)


if __name__=="__main__":
    main()
