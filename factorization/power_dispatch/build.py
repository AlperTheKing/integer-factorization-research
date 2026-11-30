"""Build scalar selectors using the original power and wide Brent libraries."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "power_sequence"
OUT = Path("/tmp").resolve() / "factor-power-dispatch"
SUFFIX = "dylib" if platform.system() == "Darwin" else "so"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified(path, expected):
    if digest(path) != expected:
        raise ValueError(f"Unexpected provider or source digest for {path}")
    return path


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    complete_receipt = json.loads((PREVIOUS / "complete_build.json").read_text())
    wide_receipt = json.loads((PREVIOUS / "wide_reference_build.json").read_text())
    pins = complete_receipt["sha256"]
    complete = Path(complete_receipt["commands"][-1][-1])
    wide = Path(wide_receipt["commands"][0][-1])
    verified(complete, pins[complete.name])
    verified(wide, wide_receipt["sha256"][wide.name])
    supplied = [Path(s) for s in complete_receipt["providers"].values()]
    for path in supplied:
        verified(path, pins[path.name])
    gmp_dir = Path(os.getenv("GMP_LIB", "/opt/homebrew/opt/gmp/lib"))
    gmp = verified(gmp_dir / f"libgmp.{SUFFIX}", pins[f"libgmp.{SUFFIX}"])
    loader = verified(PREVIOUS / "sequence.rs", pins["sequence.rs"])
    helper = verified(PREVIOUS / "refined.rs", pins["refined.rs"])
    # Keep the original loader, symbol ABI, ownership of loaded handles and
    # GMP RAII constructor/destructor exactly as in the earlier experiments.
    prefix = loader.read_text().split("struct Stages {", 1)[0]
    older = helper.read_text()
    integer = older[older.index("struct Integer("):older.index("static IMAGE:")]
    resolver = older[older.index("fn probe_function("):older.index("fn image_function()")]
    generated = OUT / "dispatch_loader.rs"
    # include! accepts module items; the original crate's leading inner doc
    # comment belongs to its own source and is omitted from the shared include.
    generated.write_text(prefix[prefix.index("use std::env;"):] + integer + resolver)
    source = HERE / "dispatch.rs"
    env = {**os.environ, "DISPATCH_LOADER": str(generated),
           "DISPATCH_DEFAULT_COMPLETE": str(complete), "DISPATCH_DEFAULT_WIDE": str(wide)}
    flags = ["rustc", "--edition=2021", "--crate-type=cdylib", "-C", "opt-level=3",
             "-C", "panic=abort", "-C", "target-cpu=generic", "-C", "no-vectorize-loops",
             "-C", "no-vectorize-slp", "-L", "native="+str(gmp_dir)]
    output_libs = []
    commands = []
    for name, cfg in (("dispatch", None), ("dispatch_raw", "raw_only"),
                      ("dispatch_residual", "residual_only")):
        binary = OUT / f"lib{name}.{SUFFIX}"
        cmd = [*flags, *(["--cfg", cfg] if cfg else []), str(source), "-o", str(binary)]
        subprocess.run(cmd, env=env, check=True)
        commands.append(cmd)
        output_libs.append(binary)

    native = ctypes.CDLL(str(output_libs[0]))
    native.pp_dispatch_primorial_bytes.restype = ctypes.c_size_t
    assert native.pp_dispatch_primorial_bytes() == 0 and native.pp_hidden_init_mode(1) == 1
    assert native.pp_dispatch_primorial_bytes() == 0 and native.pp_hidden_init_mode(0) == 1
    size = native.pp_dispatch_primorial_bytes()
    assert 0 < size < (1 << 16)
    dependencies = json.loads((PREVIOUS / "parallel_confirmation_pins.json").read_text())["sha256"]
    native_deps = [Path(p) for p in dependencies if "libflint." in Path(p).name
                   or "libmpfr." in Path(p).name]
    for p in native_deps:
        verified(p, dependencies[str(p)])
    versions = [PREVIOUS / n for n in ("complete_build.json", "wide_reference_build.json",
                                        "parallel_confirmation_pins.json")]
    files = [Path(__file__), source, loader, helper, generated, complete, wide, gmp,
             *native_deps, *supplied, *versions, *output_libs]
    manifest = dict(commands=commands, compiler=subprocess.check_output(["rustc", "-V"], text=True).strip(),
                    primorial_limit=65535, primorial_significant_bytes=size,
                    paths={p.name: str(p) for p in files}, sha256={p.name: digest(p) for p in files})
    (HERE / "build.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for binary in output_libs:
        print(binary, manifest["sha256"][binary.name])
    print("primorial significant bytes", size)


if __name__ == "__main__":
    main()
