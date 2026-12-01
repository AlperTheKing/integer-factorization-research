"""Build only the fixed-panel VO adapters. Existing reference providers are pinned separately."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ARMS={"vo_stock":9,"vo_q8":8,"vo_q9":9,"vo_q10":10,"vo_q9_native":9}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    vo,out,gmp=(Path(p).resolve() for p in sys.argv[1:])
    out.mkdir(parents=True,exist_ok=True)
    pins=json.loads((HERE.parents[1]/"measure/build.json").read_text())
    for name in ("vo_siqs208.c","vo_siqs208.h"):
        assert sha(vo/name)==pins["vo_sources_sha256"][name]
    assert sha(gmp/"lib/libgmp.dylib")==pins["gmp_sha256"]
    assert sha(HERE/"inputs.tsv")=="cde9ccaecf0ac434e3f0e62de381054bc046fe58b89ffdd8d442e0bb5326676f"
    with (HERE/"inputs.tsv").open() as f:
        ns=[int(r["n_hex"],16) for r in csv.DictReader(f,delimiter="\t")]
    assert len(ns)==len(set(ns))==14 and all(n.bit_length()==200 for n in ns)
    data=[[n>>(64*i)&((1<<64)-1) for i in range(4)] for n in ns]
    for mode in ("scalar","native"):
        flags=[] if mode=="native" else ["-fno-vectorize","-fno-slp-vectorize"]
        subprocess.run(["clang","-O3","-DNDEBUG",*flags,"-c",vo/"vo_siqs208.c","-o",out/(mode+".o")],check=True)
    outputs={}
    for arm,q in ARMS.items():
        dest=out/arm
        dest.mkdir(exist_ok=True)
        panel=dest/"fixed.rs"
        panel.write_text(f"const FIXTURES:[[u64;4];14]={data!r};\nconst DEGREE:i32={q};\n")
        mode="native" if arm.endswith("native") else "scalar"
        cmd=["rustc","--edition=2021","--crate-type","cdylib","-O","-C","target-cpu=generic",
             "-C","no-vectorize-loops","-C","no-vectorize-slp",HERE/"bridge.rs"]
        if arm=="vo_stock": cmd+=["--cfg","stock_policy"]
        for obj in (out/(mode+".o"),gmp/"lib/libgmp.dylib"):
            cmd+=["-C","link-arg="+str(obj)]
        subprocess.run(cmd+["-o",dest/"retained.dylib"],env={**os.environ,"FAMILY_PANEL":str(panel)},check=True)
        outputs[arm]=sha(dest/"retained.dylib")
    print(json.dumps(dict(source=pins["vo_sources_sha256"],adapter=sha(HERE/"bridge.rs"),
                          panel=sha(HERE/"inputs.tsv"),outputs=outputs),indent=2))


if __name__=="__main__":
    main()
