"""Untimed main-q9 decision replay and identifier-matched provider include hashes."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess

from challenge_bench import HERE,MAIN,RUST,A4,RESIDUAL,cases,sha
from compare import save_rows,validate


def main():
    build=json.loads((HERE/"mainline_build.json").read_text())
    check=MAIN.parent/"checked"
    assert sha(check)==build["sha256"][str(check)]
    group=cases()
    observed=[]
    for i,c in group.items():
        proc=subprocess.run([check,"tifafull","1",RUST,A4],input="3\n"+c["n_hex"]+"\n",text=True,
            env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL),SIQS_MAIN_Q9="1",SIQS_MAIN_WORKERS="1"),
            capture_output=True,timeout=30,check=True)
        setup,warm,reply,rss=proc.stdout.splitlines()
        assert setup.startswith("setup\t") and rss.startswith("rss\t")
        validate(warm.split("\t")[:15],"3^1",1,3,"tifa")
        f=reply.split("\t")
        validate(f[:15],c["factors"],int(c["max_exponent"]),int(c["n_hex"],16),"tifa")
        events=dict(zip(build["events"],map(int,f[15:]),strict=True)); calls=[]
        for line in proc.stderr.splitlines():
            tag,bits,provider,workers,operand=line.split("\t")
            x=int(operand,16); w=int(bits)
            assert tag=="MAINLEAF" and workers=="1" and x.bit_length()==w
            assert int(c["n_hex"],16)%x==0 and provider==("Q" if 198<=w<=206 else "M")
            calls.append((w,provider,operand))
        assert len(calls)==events["attempt"]
        observed.append(dict(id=i,leaf_entries=len(calls),q9_entries=sum(p=="Q" for w,p,n in calls),
            operand_bits=",".join(str(w) for w,p,n in calls),operand_hex=",".join(n for w,p,n in calls),
            providers=",".join(p for w,p,n in calls),a4_calls=int(f[7]),pari_fallbacks=int(f[14]),
            stock_recoveries=events["stock_fallback"]))
    save_rows(HERE/"challenge_routes.tsv",observed)
    result={}
    for panel in ("qr","st"):
        rr=[r for r in observed if r["id"][0] in panel]
        result[panel]=dict(inputs=len(rr),leaf_requests=sum(r["leaf_entries"]>0 for r in rr),
            leaf_entries=sum(r["leaf_entries"] for r in rr),q9_ids=[r["id"] for r in rr if r["q9_entries"]],
            q9_entries=sum(r["q9_entries"] for r in rr),stock_recoveries=sum(r["stock_recoveries"] for r in rr),
            pari_fallbacks=sum(r["pari_fallbacks"] for r in rr))
    lists=build["source_dependencies"]
    a,b=({Path(s).name:Path(s) for s in lists[k] if s.startswith("/private/tmp/")} for k in ("upstream","q9"))
    audit=[]
    for name in sorted(set(a)|set(b)):
        x=sha(a[name]) if name in a else ""
        y=sha(b[name]) if name in b else ""
        if x: assert x==build["sha256"][str(a[name])]
        if y: assert y==build["sha256"][str(b[name])]
        audit.append(dict(basename=name,upstream_sha256=x,q9_sha256=y,
            status=("identical" if x==y else "different") if x and y else "provider-specific"))
    save_rows(HERE/"challenge_provider_sources.tsv",audit)
    result["compiled_source_comparison"]=dict(Counter(r["status"] for r in audit))
    result["sha256"]={p.name:sha(p) for p in (Path(__file__),check,HERE/"challenge_routes.tsv",
                     HERE/"challenge_provider_sources.tsv",HERE/"mainline_build.json")}
    (HERE/"challenge_route_audit.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))


if __name__=="__main__":
    main()
