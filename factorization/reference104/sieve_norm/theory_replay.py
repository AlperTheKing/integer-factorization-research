"""Enumerate genuine native first-family polynomials; log counts, never timings."""
import argparse
import csv
from collections import Counter, defaultdict
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
FIELDS="seq variant positions omitted first_p square_visits eligible initial filtered recovered full newly_recovered lost partial preselected_for_lookup".split()
STATS=FIELDS[2:3]+FIELDS[5:]
VARIANTS="native squares block block_two union fine_only cert_two cert_one_odd cert_tiny".split()


def save(path,rows):
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    data=out.getvalue().encode()
    path.write_bytes(gzip.compress(data,mtime=0) if path.suffix==".gz" else data)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--polys",type=int,default=16)
    ap.add_argument("--out",type=Path,default=HERE)
    args=ap.parse_args()
    if args.polys<1 or args.polys>32: ap.error("use 1..32 polynomials per input")
    archive=json.loads((HERE/"profile_build.json").read_text())
    cmd=archive["builds"]["quarter"]["command"].copy()
    idx=next(i for i,v in enumerate(cmd) if v.endswith("/siqs.c"))
    src=Path(cmd[idx])
    pin=json.loads((src.parents[2]/"native-build.json").read_text())["builds"]["quarter"]["siqs.c"]
    assert hashlib.sha256(src.read_bytes()).hexdigest()==pin
    mark="static void siqs_sieve_polynomial(siqs_ctx_t *ctx, siqs_poly_t *poly) {"
    hook="  siqs_filter_candidates(ctx, poly);"
    first="  siqs_find_candidates(ctx);"
    code=src.read_text()
    assert all(code.count(s)==1 for s in (mark,hook,first))
    code=code.replace(mark,'#include "theory_oracle.h"\n'+mark).replace(hook,hook+"\n  theory_audit(ctx,poly);")
    code=code.replace(first,first+"\n  theory_capture_initial(ctx);")
    inputs=[r for r in csv.DictReader((HERE/"profile_calls.tsv").open(),delimiter="\t")
            if r["mode"]=="quarter" and r["workers"]=="1"]
    assert len(inputs)==12
    rows=[]
    relations=[]
    with tempfile.TemporaryDirectory(prefix="qs-norm-count-") as tmp:
        path=Path(tmp)
        copy=path/"siqs.c"; copy.write_text(code)
        exe=path/"capture"
        cmd[idx]=str(copy);cmd[-1]=str(exe)
        cmd[1:1]=["-I"+str(HERE),"-O1"]
        cmd.remove("-O3")
        subprocess.run(cmd,check=True)
        env={**os.environ,"THEORY_POLYS":str(args.polys)}
        for r in inputs:
            out=subprocess.run([exe,"1","/private/tmp/pairproof-a4-01/liba4pair.dylib"],
                               input=r["n"]+"\n",env=env,text=True,capture_output=True,check=True)
            batch=[dict(zip(FIELDS,line.split()[1:],strict=True)) for line in out.stdout.splitlines()
                   if line.startswith("AUDIT ")]
            assert len(batch)==args.polys*len(VARIANTS)
            rows.extend(dict(bits=r["bits"],n_hex=r["n"],k=r["k"],**line) for line in batch)
            for line in out.stdout.splitlines():
                if line.startswith("ROW "):
                    _,seq,pos,rest,mask=line.split()
                    relations.append(dict(bits=r["bits"],n_hex=r["n"],seq=seq,position=pos,rest=rest,
                        variants=",".join(v for i,v in enumerate(VARIANTS) if int(mask)&(1<<i))))
    aggregate=defaultdict(list)
    for r in rows:
        for bits in (r["bits"],"all"):
            aggregate[bits,r["variant"]].append(r)
    summaries=[]
    for (b,v),s in sorted(aggregate.items()):
        lp=Counter((r["n_hex"],r["rest"]) for r in relations if r["rest"]!="1"
                   and v in r["variants"].split(",") and b in (r["bits"],"all"))
        summaries.append(dict(bits=b,variant=v,inputs=len({r["n_hex"] for r in s}),polys=len(s),
            first_p_min=min(int(r["first_p"]) for r in s),first_p_max=max(int(r["first_p"]) for r in s),
            repeat_lp_rows=sum(c-1 for c in lp.values()),**{k:sum(int(r[k]) for r in s) for k in STATS}))
    args.out.mkdir(exist_ok=True,parents=True)
    save(args.out/"theory_counts.tsv.gz",rows)
    save(args.out/"theory_rows.tsv.gz",relations)
    save(args.out/"theory_summary.tsv",summaries)
    for r in summaries:
        if r["bits"]=="all": print(r)


if __name__=="__main__":
    main()
