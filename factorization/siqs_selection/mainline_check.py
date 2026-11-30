"""Complete native factoring controls on archived nonchallenge inputs and real PSIQS workers."""
import csv
import json
import os
from pathlib import Path
import subprocess
from collections import Counter

from mainline_build import DEST,SERVICE,CHECK,HERE,HIST,Q9,QBASE,ident
from bench import A4,RUST,RESIDUAL
from tifa_check import validate
from tifa_run import inputs


def main():
    build=json.loads((HERE/"mainline_build.json").read_text())
    assert all(ident(Path(k))==v for k,v in build["sha256"].items())
    test=DEST/"rule"
    subprocess.run(["rustc","--edition=2021","--test","-O",str(HERE/"mainline.rs"),"-o",str(test)],check=True)
    subprocess.run([test],check=True)
    observer=DEST/"observe_threads.dylib"
    subprocess.run(["clang","-O2","-dynamiclib",str(HERE/"mainline_threads.c"),"-o",str(observer)],check=True)
    # These are published transfer fixtures and the two original uniform cases,
    # each with factors proven by the previous independent PARI labeler.
    with (HIST/"transfer_inputs.tsv").open() as f:
        row=next(r for r in csv.DictReader(f,delimiter="\t") if r["bits"]=="198" and r["group"]=="balanced")
    large=dict(id="transfer-"+row["seed"]+"-"+row["bits"]+"-"+row["index"],n_hex=row["n_hex"],
               max_exponent="1",factors=",".join(v+"^1" for v in sorted([row["p_hex"],row["q_hex"]],key=lambda x:int(x,16))))
    small=inputs("k")["k-192-0"]
    none=inputs("k")["k-192-5"]
    result=[]
    def one(c,q,w,debug):
        n=int(c["n_hex"],16)
        env=dict(os.environ,SIQS_MAIN_Q9=str(q),SIQS_MAIN_WORKERS=str(w),RESIDUE_LIB=str(RESIDUAL))
        if debug: env["DYLD_INSERT_LIBRARIES"]=str(observer)
        p=subprocess.run([str(CHECK if debug else SERVICE),"tifafull","1",str(RUST),str(A4)],
                    input="3\n"+c["n_hex"]+"\n",env=env,text=True,capture_output=True,timeout=20,check=True)
        setup,warm,line,rss=p.stdout.splitlines()
        assert setup.startswith("setup\t") and rss.startswith("rss\t")
        f=line.split("\t"); wt=warm.split("\t")
        validate(wt[:15],"3^1",1,3,"tifa")
        validate(f[:15],c["factors"],int(c["max_exponent"]),n,"tifa")
        assert len(f)==len(wt)==15+(len(build["events"]) if debug else 0)
        assert f[14]=="0"
        calls=[]; helper=Counter()
        for line in p.stderr.splitlines():
            if line.startswith("MAINLEAF\t"):
                tag,bits,provider,workers,operand=line.split("\t")
                b=int(bits); x=int(operand,16)
                assert n%x==0 and b==x.bit_length() and int(workers)==w
                assert provider==("Q" if q and 198<=b<=206 else "M")
                calls.append((b,provider,operand))
            elif line.startswith("MAIN_CREATE\t"):
                helper[line.split("\t")[1]]+=1
            else: raise ValueError(line)
        if debug:
            cnt=dict(zip(build["events"],map(int,f[15:]),strict=True))
            assert len(calls)==cnt["trial_gcd"]==cnt["attempt"]==cnt["split"]
            assert cnt["divisor_gcd"]==cnt["parts"] and not cnt["stock_fallback"]
            assert not any(map(int,wt[15:]))
            if c is large:
                assert calls==[(198,"Q" if q else "M",c["n_hex"])]
                active="libq9_siqs.dylib" if q else "libupstream_siqs.dylib"
                if w==2: assert helper[active]>0,helper
                else: assert not helper[active]
            if c is small: assert calls and all(b<198 and m=="M" for b,m,_ in calls)
            if c is none: assert not calls
        else: assert not p.stderr
        result.append(dict(id=c["id"],q9=q,api_workers=w,checked=debug,leaf_operands=calls,
                           helper_creations=helper,a4=int(f[7]),pari_fallbacks=int(f[14])))
    for q in [0,1]:
        for w in [1,2]:
            one(large,q,w,True)
    for c in [small,none]: one(c,1,1,True)
    one(large,1,1,False)
    one(small,0,1,False)
    for var,value in [("SIQS_MAIN_Q9","2"),("SIQS_MAIN_WORKERS","0")]:
        env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL));env[var]=value
        p=subprocess.run([str(SERVICE),"tifafull","1",str(RUST),str(A4)],input="3\n",env=env,text=True,capture_output=True)
        assert p.returncode==2 and var in p.stderr
    # Each polynomial (and each PSIQS worker) owns its Rust root table; the
    # temporary input array is copied into Rust storage before C frees it.
    rust=(HIST/"root_table.rs").read_text()
    native=(Q9/"root_main.c").read_text()
    pool=(QBASE/"psiqs_inc.c").read_text()
    assert "square_roots: roots.to_vec()" in rust and "Box::from_raw" in rust
    assert "if (poly->fy_state) fy_roots_free(poly->fy_state);" in native
    assert "siqs_poly_init(ctx, &worker->poly);" in pool and "siqs_poly_clear(&worker->ctx, &worker->poly);" in pool
    observation=dict(requests=result,build_sha256=ident(HERE/"mainline_build.json"),observer_source=ident(HERE/"mainline_threads.c"),
                     checker=ident(Path(__file__)),release_sha256=ident(SERVICE))
    (HERE/"mainline_check.json").write_text(json.dumps(observation,indent=2)+"\n")
    print([(r["q9"],r["api_workers"],r["helper_creations"]) for r in result[:4]])


if __name__=="__main__": main()
