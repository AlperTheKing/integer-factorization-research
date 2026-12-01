"""Build the stock one-thread Yamaquasi Auto call for the fixed index table."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MANIFEST = HERE.parents[1] / "inputs.tsv"
MANIFEST_HASH = "7208f52b7bd0cdcad04689e1dca10c39f08d366adf110de4ddef99488c4b8088"
REV = "dd5868b72079cff56db12672eb454fead6c4ef55"
LOCK = "cd5b2440c5f64ad33b33592dbb604c16e58feecddf6c6a3ec337afe9accce60b"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for option in ("upstream", "cargo-home", "out"):
        ap.add_argument("--" + option, type=Path, required=True)
    args = ap.parse_args()
    repo = args.upstream.resolve()
    if subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip() != REV:
        raise ValueError("wrong Yamaquasi revision")
    if digest(MANIFEST) != MANIFEST_HASH:
        raise ValueError("fixed input manifest differs")
    with MANIFEST.open() as stream:
        table = [[(int(r["n"]) >> (64*j)) % 2**64 for j in range(4)]
                 for i, r in enumerate(csv.DictReader(stream, delimiter="\t"))
                 if int(r["idx"]) == i]
    if len(table) != 181:
        raise ValueError("unexpected fixture count or indices")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as directory:
        src = Path(directory)
        with subprocess.Popen(["git", "-C", repo, "archive", REV], stdout=subprocess.PIPE) as arch:
            subprocess.run(["tar", "-xf", "-", "-C", src], stdin=arch.stdout, check=True)
            if arch.wait():
                raise ValueError("git archive failed")
        if digest(src / "Cargo.lock") != LOCK:
            raise ValueError("upstream Cargo.lock differs")
        with (src / "Cargo.toml").open("a") as f:
            f.write('\n[[example]]\nname="fixture_auto"\npath="examples/fixture_auto.rs"\ncrate-type=["cdylib"]\n')
        shutil.copyfile(HERE / "adapter.rs", src / "examples/fixture_auto.rs")
        (src / "examples/fixtures.inc").write_text(f"const FIXTURES: [[u64;4];181]={table};\n")
        env = dict(os.environ, CARGO_HOME=str(args.cargo_home.resolve()), CARGO_TARGET_DIR=str(out/"target"),
                   RUSTFLAGS="")
        subprocess.run(["cargo", "build", "--release", "--locked", "--offline", "--example", "fixture_auto", "-j1"],
                       env=env, cwd=src, check=True)
        lib = out / "yamauto.dylib"
        shutil.copyfile(out / "target/release/examples/libfixture_auto.dylib", lib)
    print(json.dumps(dict(revision=REV, cargo_lock_sha256=LOCK, rustflags="",
                          manifest_sha256=MANIFEST_HASH, adapter_sha256=digest(HERE/"adapter.rs"),
                          dylib_sha256=digest(lib), rustc=subprocess.check_output(["rustc","-Vv"],text=True)), indent=2))


if __name__ == "__main__":
    main()
