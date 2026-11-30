"""Build the scalar reference from the pinned native TIFA and FLINT installation."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("parallel_ref", "out"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    manifest = json.loads((args.parallel_ref / "build.json").read_text())
    commands = manifest["commands"]
    tifa = next(cmd for cmd in commands if cmd[-1].endswith("/stock.dylib"))
    driver = next(cmd for cmd in commands if cmd[-1].endswith("/runner"))
    archive = next(Path(x) for x in tifa if x.endswith("/libtifa.a"))
    expected = "8f021c9d91c8d80e8f86dbde6031d258242f500bb1a386be13afefaf30195f34"
    if sha(archive) != expected:
        raise ValueError("stock TIFA archive differs from scalar release")
    src = Path(__file__).with_name("check_tifa.c").resolve()
    opts = [x for x in tifa if x.startswith(("-I", "-L", "-l"))]
    opts.extend(x for x in driver if x.startswith(("-I", "-L", "-l")) and x not in opts)
    args.out.mkdir(parents=True, exist_ok=True)
    lib = args.out / "libstockproof.dylib"
    cmd = ["clang", "-O3", "-std=c11", "-fno-vectorize", "-fno-slp-vectorize",
           "-dynamiclib", "-Wl,-install_name,@rpath/libstockproof.dylib",
           "-Wl,-exported_symbol,_stockproof_prime", "-Wl,-exported_symbol,_stockproof_audit",
           str(src), str(archive), *opts, "-o", str(lib)]
    subprocess.run(cmd, check=True)
    pins = {path.name: sha(path) for path in (archive, src, Path(__file__), lib)}
    (args.out / "build.json").write_text(json.dumps(dict(command=cmd, sha256=pins), indent=2) + "\n")


if __name__ == "__main__":
    main()
