"""Rebuild the short factoring experiment with matched conclusive-prefix policies."""
import argparse
import json
from pathlib import Path
import subprocess
from solver_build import HERE, sha
from reuse_build import edit


def pinned(manifest, basename):
    paths=[Path(s) for s in manifest["sha256"] if Path(s).name==basename]
    if len(paths)!=1:
        raise ValueError(f"Non-unique artifact {basename}")
    path=paths[0]
    if not path.exists() and (HERE/basename).exists():
        path=HERE/basename
    if sha(path)!=manifest["sha256"][str(paths[0])]:
        raise ValueError(f"Digest mismatch on {path}")
    return path


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("base","reuse","out"):
        ap.add_argument(k,type=lambda x:Path(x).resolve())
    a=ap.parse_args()
    old=json.loads((a.base/"solver-build.json").read_text())
    other=json.loads((a.reuse/"reuse-build.json").read_text())
    for file in ("solver.rs","solver_native.c","solver_pari.c"):
        expected=pinned(old,file)
        assert sha(HERE/file)==sha(expected)
    assert sha(HERE/"reuse_controls.c")==sha(pinned(other,"reuse_controls.c"))
    crypto=pinned(other,"libcrypto.a")
    a.out.mkdir(exist_ok=True)
    driver=(HERE/"solver.rs").read_text()
    driver=edit(driver,"4 | 5 | 10 if p < BOUND", "4 | 5 | 10..=14 if p < BOUND")
    driver=edit(driver,"        10 => 6,","        10 => 6,\n        11 => 9,\n        12 => 8,")
    driver=edit(driver,'        "a4_guard" => 10,','        "a4_guard" => 10,\n'
                '        "sqft_guard" => 11,\n        "mr_guard" => 12,\n'
                '        "gmp_mr_guard" => 13,\n        "openssl_guard" => 14,')
    driver=edit(driver,'unwrap_or("a4")','unwrap_or("a4_guard")')
    driver=edit(driver,"default: a4\n","default: a4_guard\n")
    driver=edit(driver,"A4, a4_guard, SQFT128 and MR128 may accept probable primes; a4_exact requires an exact decision.",
                "Guarded policies use the exact FLINT prefix, then A4, SQFT3, shared MR, GMP MR or OpenSSL. They can return probable primes.")
    rs=a.out/"guarded.rs"
    rs.write_text(driver)
    controls=(HERE/"reuse_controls.c").read_text()
    controls=edit(controls,"static BN_CTX *context;",'#include "guarded_context.h"')
    controls=edit(controls,"    context=BN_CTX_new();\n    return context!=NULL;","    return guarded_context()!=NULL;")
    controls=edit(controls,"    BN_CTX_start(context);","    BN_CTX *context=guarded_context();\n    BN_CTX_start(context);")
    new_controls=a.out/"guarded_controls.c"
    new_controls.write_text(controls)

    cc=old["commands"][0]
    cc=cc[:cc.index("-c")]+["-I"+str(HERE),"-I"+str(crypto.parent.parent/"include")]
    commands=[]; objects=[]
    for source in (HERE/"solver_pari.c",HERE/"guarded_native.c",new_controls):
        obj=a.out/(source.stem+".o")
        commands.append([*cc,"-c",str(source),"-o",str(obj)])
        objects.append(obj)
    rust=old["commands"][-1].copy()
    source=next(i for i,v in enumerate(rust) if v.endswith("/solver.rs"))
    if not(rust[source+1].endswith("solver_pari.o") and rust[source+2].endswith("solver_native.o")):
        raise ValueError("Unexpected input object layout in short build")
    rust[source:source+3]=[str(rs),*["-Clink-arg="+str(o) for o in objects],"-Clink-arg="+str(crypto)]
    exe=a.out/"runner"
    rust[-1]=str(exe)
    commands.append(rust)
    for cmd in commands: subprocess.run(cmd,check=True)
    files=[HERE/name for name in ("solver.rs","solver_native.c","solver_pari.c","guarded_native.c",
          "guarded_context.h","guarded_build.py","reuse_controls.c","reuse_build.py","solver_build.py")]
    files.extend([rs,new_controls,a.base/"solver-build.json",a.reuse/"reuse-build.json",exe,crypto])
    (a.out/"guarded-build.json").write_text(json.dumps(dict(commands=commands,
        sha256={str(p):sha(p) for p in files}),indent=2)+"\n")


if __name__=="__main__":
    main()
