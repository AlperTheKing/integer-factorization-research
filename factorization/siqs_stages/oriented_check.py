"""Check individual GMP identities and actual full TIFA/A4 outputs without timing."""
import json
import os
from pathlib import Path
import subprocess

from oriented_build import DEST, DISPATCH, EVENTS, HERE, TIFA, ident
from bench import A4, RUST, RESIDUAL
from tifa_check import validate
from tifa_run import inputs


def main():
    build=json.loads((HERE/"oriented_build.json").read_text())
    for path,digest in build["sha256"].items():
        assert ident(Path(path)) == digest, path
    fixture=DEST/"fixture"
    source=HERE/"oriented_fixture.c"
    common=build["commands"][-1]
    includes=[x for x in common if x.startswith("-I")]
    subprocess.run(["clang","-O2","-DORIENTED_CHECK","-std=c11",*includes,"-I"+str(HERE),
                    str(source),str(DEST/"oriented-rust.o"),"-L/opt/homebrew/opt/gmp/lib",
                    "-lgmp","-o",str(fixture)],check=True)
    counts=list(map(int,subprocess.check_output([fixture],text=True).split()))
    assert len(counts)==4 and min(counts)>0
    cases=inputs("k")
    ids=["k-192-0","k-192-3","k-192-5","k-192-6"]
    targets=[cases[i] for i in ids]
    stream="".join(x["n_hex"]+"\n" for x in targets)
    totals=[0]*len(EVENTS)
    vis={}
    results={}
    for label,exe in [("stock",DEST.parent/"driver"),("release",DEST/"driver"),("audit",DEST/"checked")]:
        cmd=[str(exe),"tifafull","1",str(RUST),str(A4)]
        proc=subprocess.run(cmd,input=stream,env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL)),
                            text=True,capture_output=True,timeout=15,check=True)
        setup,*rows,rss=proc.stdout.splitlines()
        assert setup.startswith("setup\t") and rss.startswith("rss\t")
        for i,c,row in zip(ids,targets,rows,strict=True):
            f=row.split("\t")
            validate(f[:15],c["factors"],int(c["max_exponent"]),int(c["n_hex"],16),"tifa")
            assert len(f)==15+(len(EVENTS) if label=="audit" else 0) and int(f[14])==0
            outcome=(f[6],f[7],f[8],f[13],f[14])
            assert results.setdefault(i,outcome)==outcome
            if label=="audit":
                events=list(map(int,f[15:]))
                mat,dup,plus,minus,fall,nonunit,stock,restored=events
                assert mat==dup+plus+minus+fall+stock and nonunit<=fall+stock
                totals=[x+y for x,y in zip(totals,events)]
                vis[i]=dict(zip(EVENTS,events))
    assert min(totals[2:4])>0
    report=dict(fixture_sha256=ident(source),build_sha256=ident(HERE/"oriented_build.json"),
                checker_sha256=ident(Path(__file__)),synthetic=dict(zip(
                    ["plus","minus","fallback_unit","fallback_nonunit"],counts)),
                actual_requests=3*len(ids),cases=vis,total_events=dict(zip(EVENTS,totals)))
    (HERE/"oriented_check.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))


if __name__=="__main__": main()
