"""Check the complete native leaf on ordinary inputs and synthetic exceptional partitions."""
import json
import os
from pathlib import Path
import shutil
import subprocess

from external_leaf_build import DEST,HERE,EVENTS,ident
from bench import A4,RUST,RESIDUAL
from tifa_check import validate
from tifa_run import inputs


def main():
    build=json.loads((HERE/"external_leaf_build.json").read_text())
    assert all(ident(Path(p))==v for p,v in build["sha256"].items())
    fixture=HERE/"external_leaf_fixture.c"
    exe=DEST/"fixture"
    before=build["commands"][-2]
    lib=Path(next(p for p in build["commands"][-1] if p.endswith("/lib/libtifa.a")))
    common=[*before[:before.index("-c")],"-I"+str(DEST),"-DLEAF_FIXTURE_MAIN"]
    libs=["-L/opt/homebrew/opt/gmp/lib","-lgmp","-lm","-lpthread"]
    subprocess.run([*common,str(fixture),str(DEST/"external_leaf.o"),str(lib),*libs,"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
    fake=DEST/"no_split"
    fake.mkdir(exist_ok=True)
    shutil.copy2(DEST/"checked",fake/"checked")
    subprocess.run(["clang","-std=c11","-O2","-I/opt/homebrew/opt/gmp/include","-dynamiclib",
                    str(fixture),*libs,"-o",str(fake/"libexternal_gmp_siqs.dylib")],check=True)
    cases={**inputs("k"),**inputs("l")}
    env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL))
    results={}
    totals=[0]*len(EVENTS); pass_count=a4=0
    def check(i,exe,kind):
        nonlocal totals,pass_count,a4
        c=cases[i]
        proc=subprocess.run([str(exe),"tifafull","1",str(RUST),str(A4)],env=env,
                            input=c["n_hex"]+"\n",capture_output=True,text=True,timeout=15,check=True)
        setup,row,rss=proc.stdout.splitlines()
        assert setup.startswith("setup\t") and rss.startswith("rss\t")
        f=row.split("\t")
        validate(f[:15],c["factors"],int(c["max_exponent"]),int(c["n_hex"],16),"tifa")
        assert f[14]=="0"
        if kind=="release": assert len(f)==15
        else:
            v=list(map(int,f[15:]))
            assert len(v)==len(EVENTS)
            d=dict(zip(EVENTS,v))
            assert d["trial_gcd"]==d["attempt"] and d["divisor_gcd"]==d["parts"]
            if kind=="forced":
                assert d["no_split"]>0 and d["stock_fallback"]==d["no_split"] and d["split"]==0
                return d
            assert d["attempt"]==d["split"]+d["no_split"]+d["bad"]+d["recurse_failed"]
            totals=[a+b for a,b in zip(totals,v)]
            results[i]=d
        pass_count+=1
        a4+=int(f[7])
    for i in cases:
        check(i,DEST/"checked","audit")
    for i in ["k-192-0","k-192-3","k-192-5","k-192-6"]:
        check(i,DEST/"driver","release")
    forced=check("k-192-0",fake/"checked","forced")
    report=dict(checked_requests=len(cases),release_requests=pass_count-len(cases),A4=a4,
                natural=dict(zip(EVENTS,totals)),forced_public_stock_fallback=forced,
                fixture_cases=6,fixture_source=ident(fixture),checker=ident(Path(__file__)),
                build_sha256=ident(HERE/"external_leaf_build.json"),cases=results)
    (HERE/"external_leaf_check.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report["natural"],forced)


if __name__=="__main__": main()
