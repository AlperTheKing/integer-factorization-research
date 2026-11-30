"""Record O/P leaf operands for both fixed policies; verify releases separately."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess

from build_router import CHECK,DEST,ENV,EVENTS,HERE,LEAF,SERVICE,STAGES,ident
from bench import A4,RESIDUAL,RUST
from ordinary import read_rows
from tifa_check import validate


def check(case,threshold,exe,debug):
    n=int(case["n_hex"],16)
    env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL),PROBE_ROTATION_SEED="592811")
    if threshold is None: env.pop(ENV,None)
    else: env[ENV]=str(threshold)
    command=[str(exe),"tifafull","1",str(RUST),str(A4)]
    p=subprocess.run(command,input="3\n"+case["n_hex"]+"\n",env=env,text=True,capture_output=True,timeout=20,check=True)
    setup,warm,scored,rss=p.stdout.splitlines()
    assert setup.startswith("setup\t") and rss.startswith("rss\t")
    w=warm.split("\t"); f=scored.split("\t")
    validate(w[:15],"3^1",1,3,"tifa")
    validate(f[:15],case["factors"],int(case["max_exponent"]),n,"tifa")
    assert f[14]=="0"
    if not debug:
        assert len(f)==len(w)==15 and not p.stderr
        return
    assert len(f)==len(w)==15+len(EVENTS) and not any(map(int,w[15:]))
    counters=dict(zip(EVENTS,map(int,f[15:]),strict=True))
    ops=[]; failed=[]
    for line in p.stderr.splitlines():
        label,request,bits,route,hexnum=line.split("\t")
        assert label=="ROUTER" and request=="2"
        x=int(hexnum,16)
        assert 1<x<=n and n%x==0 and x.bit_length()==int(bits)
        if route=="F":
            failed.append(hexnum)
            continue
        t=513 if threshold is None else threshold
        expected=int(bits)<=512 and (int(bits)>=t if t>=0 else int(bits)<-t)
        assert route==("E" if expected else "C")
        ops.append((bits,hexnum,route))
    assert len(failed)==counters["stock_fallback"]
    assert counters["attempt"]==counters["trial_gcd"]==sum(x[2]=="E" for x in ops)
    assert counters["parts"]==counters["divisor_gcd"]
    assert all(any(x[1]==v and x[2]=="E" for x in ops) for v in failed)
    return dict(id=case["id"],n_hex=case["n_hex"],router_threshold=threshold,entered=len(ops),
                operand_bits=",".join(x[0] for x in ops),operand_hex=",".join(x[1] for x in ops),
                routes=",".join(x[2] for x in ops),a4_calls=int(f[7]),stock_fallbacks=len(failed),pari_fallbacks=int(f[14]))


def save(path,rows):
    tmp=path.with_suffix(".tmp")
    with tmp.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def main():
    receipt=json.loads((HERE/"build_router.json").read_text())
    assert all(ident(Path(p))==digest for p,digest in receipt["sha256"].items())
    tests=DEST/"router_tests"
    subprocess.run(["rustc","--edition=2021","--test",str(HERE/"router.rs"),"-O","-o",str(tests)],check=True)
    subprocess.run([str(tests)],check=True)
    inputs=read_rows(STAGES/"confirmation_inputs.tsv.gz")
    assert len(inputs)==64 and {c["id"][0] for c in inputs}=={"o","p"}
    rows=[]; common_first=common_all=0
    for c in inputs:
        e,combined=[check(c,t,CHECK,True) for t in (0,513)]
        ea=[x for x in e["operand_hex"].split(",") if x]
        ca=[x for x in combined["operand_hex"].split(",") if x]
        assert ea[:1]==ca[:1]
        common_first+=(ea[:1]==ca[:1])
        common_all+=(ea==ca)
        rows.extend([e,combined])
    output=HERE/"router_op.tsv"
    save(output,rows)
    # Exact, inverted and default threshold semantics are separately exercised
    # at the particular leaf widths observed by the endpoint controls.
    by_id={c["id"]:c for c in inputs}
    diagnostic=release=0
    for row in [r for r in rows if r["router_threshold"]==0 and r["entered"]][:3]:
        c=by_id[row["id"]]
        b=int(row["operand_bits"].split(",")[0])
        for t in (b,-b,b+1,-b-1,None):
            check(c,t,CHECK,True); diagnostic+=1
            check(c,t,SERVICE,False); release+=1
    # Force the actual external miss, verify the same input falls back into
    # the combined archive and the enclosing complete call passes A4.
    fake=DEST/"nosplit"
    fake.mkdir(exist_ok=True)
    shutil.copy2(CHECK,fake/"checked")
    shutil.copy2(LEAF/"no_split/libexternal_gmp_siqs.dylib",fake/"libexternal_gmp_siqs.dylib")
    first=next(r for r in rows if r["entered"])
    forced=check(by_id[first["id"]],0,fake/"checked",True)
    assert forced["stock_fallbacks"] and not forced["pari_fallbacks"]
    rejected=subprocess.run([str(SERVICE),"tifafull","1",str(RUST),str(A4)],input="3\n",text=True,
                            env=dict(os.environ,SIQS_LEAF_THRESHOLD="514"),capture_output=True)
    assert rejected.returncode==2 and ENV in rejected.stderr
    result=dict(diagnostic_requests=len(rows),same_first_operand_or_both_absent=common_first,
                same_all_operands=common_all,additional_threshold_diagnostics=diagnostic,
                release_requests=release,forced_combined_fallback=forced,sha256={str(p):ident(p)
                    for p in [HERE/"build_router.json",Path(__file__),output,STAGES/"confirmation_inputs.tsv.gz"]})
    (HERE/"router_check.json").write_text(json.dumps(result,indent=2)+"\n")
    print(common_first,common_all,diagnostic,release)


if __name__=="__main__": main()
