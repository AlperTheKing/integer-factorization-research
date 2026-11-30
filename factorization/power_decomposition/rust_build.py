"""Build the two generic-scalar perfect-power methods on LP64 macOS/Linux."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess

HERE = Path(__file__).resolve().parent

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("/tmp").resolve() / "power-decomposition")
    parser.add_argument("--gmp-lib", type=Path, default=os.environ.get("GMP_LIB", "/opt/homebrew/opt/gmp/lib"))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    suffix = "dylib" if platform.system() == "Darwin" else "so"
    lib = args.gmp_lib / ("libgmp." + suffix)
    if ctypes.sizeof(ctypes.c_ulong) != 8:
        raise RuntimeError("This native GMP binding needs 64-bit unsigned long")
    if ctypes.c_int.in_dll(ctypes.CDLL(str(lib)), "__gmp_bits_per_limb").value != 64:
        raise RuntimeError("This native GMP binding needs nail-free 64-bit limbs")
    binary = args.out / ("libpp_rust." + suffix)
    command = ["rustc", "--edition=2021", "--crate-type=cdylib", "-C", "opt-level=3", "-C", "panic=abort",
               "-C", "target-cpu=generic", "-C", "no-vectorize-loops", "-C", "no-vectorize-slp",
               "-L", "native=" + str(args.gmp_lib), str(HERE / "power.rs"), "-o", str(binary)]
    subprocess.run(command, check=True)
    info = {"compiler": subprocess.check_output(["rustc", "-V"], text=True).strip(),
            "host": platform.machine(), "command": command,
            "sha256": {p.name: sha(p) for p in (HERE / "power.rs", Path(__file__).resolve(), lib, binary)}}
    (HERE / "rust_build.json").write_text(json.dumps(info, indent=2) + "\n")
    print(binary)

if __name__ == "__main__":
    main()
