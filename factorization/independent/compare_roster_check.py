"""Exercise final-roster rejection using temporary dummy artifacts and public, untimed fixtures."""
import argparse
from copy import deepcopy
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode=True
from compare_report import run
from compare_roster import ROLES,SCHEMA,attestation,expected_methods,hash_file,header,parse,raw_attestation,validate_files,verify_loaded

HERE=Path(__file__).resolve().parent


def reject(thunk):
    try:
        thunk()
    except (ValueError,FileNotFoundError):
        return
    raise AssertionError("invalid input was accepted")


def exercise(root,ref):
    doc={"schema":SCHEMA,"reference_sha256":hash_file(ref),"candidates":[]}
    dep=root/"constant.txt"
    dep.write_text("public test constant")
    for i,role in enumerate(sorted(ROLES)):
        source=root/f"dummy{i}.py"
        source.write_text(f"# Public no-op fixture {i}\ndef split(n):\n    return None\n")
        doc["candidates"].append({"name":"fixture-"+str(i),"role":role,"kind":"python","entry":"split","path":source.name,
                                  "sha256":hash_file(source)})
    doc["candidates"][0]["dependencies"]=[{"path":dep.name,"sha256":hash_file(dep)}]
    roster=root/"roster.json"
    def render(d):
        roster.write_text(json.dumps(d)+"\n")
        return roster
    inputs,att=validate_files(render(doc),ref)
    assert len(inputs)==4 and att["mode"]=="final"
    reject(lambda:validate_files(roster,ref,inputs[:-1]))
    reject(lambda:validate_files(roster,ref,inputs+[inputs[0]]))
    for typ in ("missing","name","role","entry","candidate_digest","reference_digest","dependency_digest"):
        damaged=deepcopy(doc)
        c=damaged["candidates"]
        if typ=="missing": c.pop()
        elif typ=="name": c[0]["name"]=c[1]["name"]
        elif typ=="role": c[0]["role"]=c[1]["role"]
        elif typ=="entry": c[0].update(path=c[1]["path"],sha256=c[1]["sha256"])
        elif typ=="candidate_digest": c[0]["sha256"]="0"*64
        elif typ=="reference_digest": damaged["reference_sha256"]="0"*64
        else: c[0]["dependencies"][0]["sha256"]="0"*64
        reject(lambda:validate_files(render(damaged),ref))
    rh,restored=parse(render(doc))
    assert att==attestation(rh,restored,"final")
    receipt=root/"raw.tsv"
    receipt.write_text(header(att)+"\n"+header(att)+"\n")
    reject(lambda:raw_attestation(receipt))
    # Build a synthetic clock ledger from public fixture labels: no timed solver calls.
    with (HERE.parent/"results/adic104-bench-inputs.tsv").open() as f:
        old=list(csv.DictReader(f,delimiter="\t"))
    manifest=[dict(r,panel="1" if r["seed"]==old[0]["seed"] else "2") for r in old]
    methods=expected_methods(doc)
    fake=[dict(r,method=m,sweep=i,prime1_hex=r["p_hex"],prime2_hex=r["q_hex"],candidate_hit=0,flint_fallback=0,
               wall_ns=1000,cpu_ns=1000) for r in manifest for m in methods for i in range(1,7)]
    def report(raw): run(manifest,raw,io.StringIO(),methods)
    report(fake)
    reject(lambda:report([r for r in fake if r["method"]!="fixture-0"]))
    reject(lambda:report([r for r in fake if r["method"]!="empty-python"]))
    reject(lambda:report(fake+[dict(r,method="extra") for r in fake if r["method"]=="fixture-1"]))
    public=root/"public.tsv"
    with public.open("w") as f:
        w=csv.DictWriter(f,fieldnames=manifest[0],delimiter="\t")
        w.writeheader()
        w.writerows((manifest[0],manifest[32]))
    # Run the real reference on only two already public numbers; no factorization timers.
    cmd=[sys.executable,"-B",str(HERE/"compare_run.py"),str(ref),str(public),"--check-only","--roster",str(roster)]
    contents=subprocess.check_output(cmd,text=True)
    receipt.write_text(contents)
    if raw_attestation(receipt)!=attestation(rh,restored,"check-only"): raise ValueError("bad smoke provenance")
    rows=list(csv.DictReader((l for l in contents.splitlines() if not l.startswith("#")),delimiter="\t"))
    if len(rows)!=2*len(methods) or any(r["wall_ns"]!="0" or r["cpu_ns"]!="0" for r in rows):
        raise ValueError("incorrect untimed public smoke")
    verify_loaded(receipt,restored)
    receipt.write_text(contents.replace("source_sha256="+doc["candidates"][0]["sha256"],"source_sha256="+"0"*64))
    reject(lambda:verify_loaded(receipt,restored))
    full_public=root/"public-manifest.tsv"
    with full_public.open("w") as f:
        w=csv.DictWriter(f,fieldnames=manifest[0],delimiter="\t")
        w.writeheader()
        w.writerows(manifest)
    fake_raw=root/"simulated.tsv"
    with fake_raw.open("w") as f:
        print(header(att),file=f)
        for line in contents.splitlines():
            if line.startswith("# candidate="): print(line,file=f)
        w=csv.DictWriter(f,fieldnames=fake[0],delimiter="\t")
        w.writeheader()
        w.writerows(fake)
    summary=root/"simulated-report.tsv"
    report_cmd=[sys.executable,"-B",str(HERE/"compare_report.py"),str(full_public),str(fake_raw),str(summary),
                "--roster",str(roster)]
    subprocess.run(report_cmd,check=True)
    if raw_attestation(summary)!=att: raise ValueError("summary lost verified roster")
    fake_raw.write_text(fake_raw.read_text().replace('"mode":"final"','"mode":"check-only"',1))
    if subprocess.run(report_cmd,stderr=subprocess.DEVNULL).returncode==0:
        raise ValueError("check-only data relabelled as final")
    print(f"public untimed factor outputs={len(rows)}; roster, dependency, method omission, load digest and full reporting checks passed")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("reference",type=Path)
    a=ap.parse_args()
    with TemporaryDirectory(prefix="asal-public-roster-test-") as tmp:
        exercise(Path(tmp),a.reference.resolve())
