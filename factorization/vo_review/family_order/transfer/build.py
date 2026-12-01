"""Rebuild the previous fixture-adapter and native choices for this fixed manifest."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent/"bench"
FIXTURE_SHA = "2226fde85f7195946867107f8497051030325d58dc560c48d9f2bb9a37563536"
ARMS = ("scalar_q8","scalar_q9","native_q8","native_q9")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    vo,out,gmp = (Path(path).resolve() for path in sys.argv[1:])
    out.mkdir(parents=True,exist_ok=True)
    previous = json.loads((BENCH/"build.json").read_text())
    previous_native = json.loads((HERE.parents[1]/"measure/build.json").read_text())
    assert sha(HERE/"inputs.tsv") == FIXTURE_SHA
    assert sha(BENCH/"bridge.rs") == previous["adapter"]
    assert sha(gmp/"lib/libgmp.dylib") == previous_native["gmp_sha256"]
    for s in ("vo_siqs208.c","vo_siqs208.h"):
        assert sha(vo/s) == previous["source"][s]

    with (HERE/"inputs.tsv").open() as f:
        vals = [int(r["n_hex"],16) for r in csv.DictReader(f,delimiter="\t")]
    assert len(set(vals)) == len(vals) == 24 and {n.bit_length() for n in vals}=={198,200,206}
    fixture_words = [[n >> (64*i) & ((1<<64)-1) for i in range(4)] for n in vals]
    # The upstream factor path and the Rust adapter logic stay shared across both degrees.
    code = (BENCH/"bridge.rs").read_text()
    for old,new in [
        ("if cap != 1 || __gmpz_sizeinbase(n,2) != 200", "let width = __gmpz_sizeinbase(n,2);\n    if cap != 1 || !matches!(width,198|200|206)"),
        ("vo_siqs208_default_params(200)", "vo_siqs208_default_params(width as i32)"),
    ]:
        assert code.count(old) == 1
        code = code.replace(old,new)
    bridge = out/"bridge.rs"
    bridge.write_text(code)
    compiled = {}
    objects = {}
    for mode in ("scalar","native"):
        obj = out/(mode+".o")
        flags = ["-fno-vectorize","-fno-slp-vectorize"] if mode=="scalar" else []
        subprocess.run(["clang","-O3","-DNDEBUG",*flags,"-c",vo/"vo_siqs208.c","-o",obj],check=True)
        objects[mode] = sha(obj)
        for degree in (8,9):
            name = f"{mode}_q{degree}"
            directory = out/name
            directory.mkdir(exist_ok=True)
            panel = directory/"fixed.rs"
            panel.write_text(f"const FIXTURES:[[u64;4];24]={fixture_words!r};\nconst DEGREE:i32={degree};\n")
            output = directory/"retained.dylib"
            cmd = ["rustc","--edition=2021","--crate-type","cdylib","-O","-C","target-cpu=generic",
                   "-C","no-vectorize-loops","-C","no-vectorize-slp",bridge,"-C","link-arg="+str(obj),
                   "-C","link-arg="+str(gmp/"lib/libgmp.dylib"),"-o",output]
            subprocess.run(cmd,env={**os.environ,"FAMILY_PANEL":str(panel)},check=True)
            compiled[name] = sha(output)
    print(json.dumps(dict(panel=FIXTURE_SHA,adapter_base=previous["adapter"],adapter=sha(bridge),
                          gmp=previous_native["gmp_sha256"],source=previous["source"]["vo_siqs208.c"],
                          header=previous["source"]["vo_siqs208.h"],objects=objects,outputs=compiled),indent=2))


if __name__ == "__main__":
    main()
