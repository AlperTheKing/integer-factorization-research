"""Recompile frozen VO programs with just the new 24-entry admission table."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
WORKERS = HERE.parent
PANEL = HERE/"fixtures/inputs.tsv"
PANEL_SHA = "eee8dec5898477b44a2633613aa870e8bf559ae173e924c7d5631ef75701367f"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_check(path, expected):
    if sha(path) != expected:
        raise ValueError(f"Unexpected source or binary fingerprint for {path}")


def compile_rust(source, obj, table, out, gmp):
    subprocess.run(["rustc","--edition=2021","--crate-type","cdylib","-O",
                    "-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp",
                    source,"-C",f"link-arg={obj}","-C",f"link-arg={gmp}","-o",out],
                   env={**os.environ,"FAMILY_PANEL":str(table)},check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vo_source",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--templates",type=Path,default=Path("/private/tmp/vo-family-workers-01"))
    parser.add_argument("--original",type=Path,default=Path("/private/tmp/family-order-transfer-fixture"))
    parser.add_argument("--gmp",type=Path,default=Path("/opt/homebrew/opt/gmp/lib/libgmp.dylib"))
    args=parser.parse_args()
    old=json.loads((WORKERS.parent/"family_order/transfer/build.json").read_text())
    coop=json.loads((WORKERS/"one_input/build.json").read_text())
    out=args.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    source_check(PANEL,PANEL_SHA)
    source_check(args.gmp,old["gmp"])
    source_check(args.vo_source/"vo_siqs208.h",old["header"])
    source_check(args.original/"bridge.rs",old["adapter"])
    source_check(args.templates/"worker.rs",coop["generated_rust"])
    for name,key in (("observed.c","generated_c"),("stock_observer.c","stock_observer")):
        source_check(args.templates/name,coop[key])
        shutil.copyfile(args.templates/name,out/name)
    with PANEL.open() as f:
        ns=[int(r["n_hex"],16) for r in csv.DictReader(f,delimiter="\t")]
    assert len(ns)==len(set(ns))==24
    words=[[n>>(64*i)&((1<<64)-1) for i in range(4)] for n in ns]
    table=out/"panel.rs"
    table.write_text(f"const FIXTURES:[[u64;4];24]={words!r};\n")
    direct=out/"fixed.rs"
    direct.write_text(table.read_text()+"const DEGREE:i32=8;\n")
    literals=["{{"+",".join(f"{w}ULL" for w in row)+"}},\n" for row in words]
    (out/"panel.inc").write_text("#define FIXTURE_COUNT 24\nstatic const u256 fixture_n[FIXTURE_COUNT]={\n"
                                 +"".join(literals)+"};\n")
    outputs={}
    for mode in ("native","scalar"):
        obj=args.original/(mode+".o")
        source_check(obj,old["objects"][mode])
        arm=out/(mode+"_q8")
        arm.mkdir(exist_ok=True)
        lib=arm/"retained.dylib"
        compile_rust(args.original/"bridge.rs",obj,direct,lib,args.gmp.resolve())
        outputs[arm.name]=sha(lib)
    for mode in ("coop_native","coop_scalar","audit","stock-audit"):
        source=out/("stock_observer.c" if mode=="stock-audit" else "observed.c")
        arm=out/mode
        arm.mkdir(exist_ok=True)
        obj=arm/"observed.o"
        flags=["-fno-vectorize","-fno-slp-vectorize"] if mode=="coop_scalar" else []
        if mode.endswith("audit"):
            flags.append("-DFIXTURE_AUDIT")
        subprocess.run(["clang","-O3","-DNDEBUG","-fvisibility=hidden",*flags,
                        "-I"+str(args.vo_source.resolve()),"-c",source,"-o",obj],check=True)
        lib=arm/"retained.dylib"
        compile_rust(args.templates/"worker.rs",obj,table,lib,args.gmp.resolve())
        outputs[mode]=sha(lib)
    receipt=dict(panel=PANEL_SHA,outputs=outputs,source=old["source"],header=old["header"],
                 direct_adapter=old["adapter"],direct_objects=old["objects"],gmp=old["gmp"],
                 collector=coop["generated_c"],observer=coop["stock_observer"],rust=coop["generated_rust"])
    (HERE/"build.json").write_text(json.dumps(receipt,indent=2)+"\n")


if __name__=="__main__":
    main()
