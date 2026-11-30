"""Build the two wheel-free classical controls against frozen arithmetic providers."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "power_sequence"
OUT = Path("/tmp").resolve() / "factor-power-dispatch"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ext = "dylib" if platform.system() == "Darwin" else "so"
    plan = json.loads((OLD / "complete_build.json").read_text())
    stock = json.loads((OLD / "wide_reference_build.json").read_text())
    wide = Path("/tmp").resolve() / "factor-power-sequence" / f"libwide_ref.{ext}"
    loader, helpers = OLD/"sequence.rs", OLD/"refined.rs"
    gmp = Path(os.getenv("GMP_LIB", "/opt/homebrew/opt/gmp/lib")) / f"libgmp.{ext}"
    for path in (gmp, loader, helpers):
        assert digest(path) == plan["sha256"][path.name]
    assert digest(wide) == stock["sha256"][wide.name]
    base = loader.read_text().split("struct Stages {", 1)[0]
    common = helpers.read_text()
    gmp_ffi = common[common.index('#[link(name = "gmp")]'):common.index('static IMAGE:')]
    resolver = common[common.index('fn probe_function('):common.index('fn image_function()')]
    source = HERE / "controls.rs"
    expanded = OUT / "controls_provider.rs"
    expanded.write_text(base + gmp_ffi + resolver + source.read_text())
    lib = OUT / f"libdispatch_control.{ext}"
    cmd = ["rustc", "--edition=2021", "--crate-type=cdylib", "-C", "opt-level=3", "-C", "panic=abort",
           "-C", "target-cpu=generic", "-C", "no-vectorize-loops", "-C", "no-vectorize-slp",
           "-L", "native="+str(gmp.parent), str(expanded), "-o", str(lib)]
    subprocess.run(cmd,env={**os.environ,"CONTROL_WIDE":str(wide)},check=True)
    files = (wide, gmp, loader, helpers, source, expanded, lib, Path(__file__))
    info = dict(command=cmd, providers=dict(wide=str(wide),gmp=str(gmp)), binary=str(lib),
                sha256={p.name:digest(p) for p in files})
    (HERE/"controls_build.json").write_text(json.dumps(info,indent=2)+"\n")
    print(lib,info["sha256"][lib.name])


if __name__ == "__main__":
    main()
