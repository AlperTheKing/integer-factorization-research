"""Build a scalar PARI core probe against the PARI symbols in the pinned driver."""
import json
from pathlib import Path
import platform
import subprocess

from run import DRIVER, HERE, PREVIOUS
from sequence_build import digest

OUT = Path("/tmp").resolve() / "factor-power-sequence"
SUFFIX = "dylib" if platform.system() == "Darwin" else "so"
LIB = OUT / f"libcore_reference.{SUFFIX}"


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    pins = json.loads((HERE / "broad_pins.json").read_text())["hashes"]
    if digest(DRIVER) != pins[DRIVER.name]:
        raise ValueError("driver differs from resident pin")
    flags = json.loads((PREVIOUS / "classical_build.json").read_text())["command"]
    include_dirs = [s for s in flags if s.startswith("-I")]
    library_dirs = [s for s in flags if s.startswith("-L")]
    if platform.system() == "Darwin":
        linkage = ["-bundle", "-bundle_loader", str(DRIVER)]
    else:
        # The ELF executable must export the symbols of its linked PARI.
        linkage = ["-shared"]
    src = HERE / "core_reference.c"
    cmd = ["clang", "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror", "-fPIC",
           "-fno-vectorize", "-fno-slp-vectorize", *linkage, *include_dirs,
           *library_dirs, str(src), "-lgmp", "-o", str(LIB)]
    subprocess.run(cmd, check=True)
    paths = [src, Path(__file__), LIB, DRIVER]
    receipt = dict(command=cmd, sha256={p.name:digest(p) for p in paths},
                   compiler=subprocess.check_output(["clang", "--version"],text=True).strip(),
                   PARI="resolve from the initialized single-engine parent executable")
    (HERE / "core_reference_build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(LIB, digest(LIB))


if __name__ == "__main__":
    main()
