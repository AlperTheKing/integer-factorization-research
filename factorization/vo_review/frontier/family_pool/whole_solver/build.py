"""Build a fixed-fixture example against the pinned existing portable Yamaquasi source."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
CASES = HERE.parents[2] / "measure/gate_inputs.tsv"
REV = "dd5868b72079cff56db12672eb454fead6c4ef55"
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("portable", "upstream", "wide", "cargo", "out"):
        ap.add_argument("--"+arg, required=True, type=Path)
    args = ap.parse_args()
    src, ref, out = args.portable.resolve(), args.upstream.resolve(), args.out.resolve()
    if digest(src/"Cargo.lock") != "3790193d376374eebf3fe3504b45eda1e32862ea38b2d29e1a71ed1c5d77e0be":
        raise ValueError("unexpected portable dependency lock")
    wide_hash = hashlib.sha256()
    for path in sorted((args.wide/"src").rglob("*.rs")):
        wide_hash.update(path.relative_to(args.wide).as_posix().encode()+b"\0"+hashlib.sha256(path.read_bytes()).digest())
    if wide_hash.hexdigest() != "694b35607e4edf8a777df37b7084a0dba16f9a0e5d51f2c2ead534a40fe97571":
        raise ValueError("unexpected portable wide source")
    if subprocess.check_output(["git", "-C", str(ref), "rev-parse", "HEAD"], text=True).strip() != REV:
        raise ValueError("wrong upstream revision")
    for path in (ref / "src").rglob("*.rs"):
        rel = path.relative_to(ref)
        if (src / rel).read_bytes() != subprocess.check_output(["git", "-C", str(ref), "show", f"{REV}:{rel}"]):
            raise ValueError(("source mismatch", rel))
    if digest(CASES) != "1881850b9d5b2997df3642e9c1c4e6d6758a2e4eadcc8010d2632374e9ecb570":
        raise ValueError("wrong panel")
    sandbox = out / "source"
    shutil.copytree(src, sandbox, ignore=shutil.ignore_patterns(".git","target"), dirs_exist_ok=True)
    shutil.copytree(args.wide, out / "wide-0.7.33", dirs_exist_ok=True)
    with (sandbox / "Cargo.toml").open("a") as f:
        f.write('\n[[example]]\nname="fixed_fixture"\npath="examples/fixed_fixture.rs"\ncrate-type=["cdylib"]\n')
    shutil.copyfile(HERE / "bridge.rs", sandbox / "examples/fixed_fixture.rs")
    with CASES.open() as f:
        cases = [int(r["n"]) for r in csv.DictReader(f, delimiter="\t") if r["bits"] == "130"]
    if len(cases) != 8:
        raise ValueError("incomplete panel")
    words = [[(n >> (64*i)) % 2**64 for i in range(4)] for n in cases]
    (sandbox / "examples/fixtures.inc").write_text(f"const FIXTURES:[[u64;4];8]={words};\n")
    env = dict(os.environ, CARGO_HOME=str(args.cargo.resolve()), CARGO_TARGET_DIR=str(out/"target"),
               RUSTFLAGS="-C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp")
    subprocess.run(["cargo","build","--release","--locked","--offline","--example","fixed_fixture","-j1"],
                   env=env,cwd=sandbox,check=True)
    lib = out/"fixed_fixture.dylib"
    shutil.copyfile(out/"target/release/examples/libfixed_fixture.dylib", lib)
    print(json.dumps({"revision":REV,"lock_sha256":digest(src/"Cargo.lock"),"rustflags":env["RUSTFLAGS"],
                      "adapter_sha256":digest(HERE/"bridge.rs"),"lib_sha256":digest(lib),
                      "rustc":subprocess.check_output(["rustc","--version"],text=True).strip()}))

if __name__ == "__main__":
    main()
