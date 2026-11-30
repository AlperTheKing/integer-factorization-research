"""Build the scalar comparator linked to the existing stock Brent provider at load time."""
import argparse
import json
from pathlib import Path
import platform
import subprocess

from sequence_build import HERE, PREVIOUS, digest


def main():
    darwin = platform.system() == "Darwin"
    ext = "dylib" if darwin else "so"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("/tmp").resolve()/"factor-power-sequence")
    parser.add_argument("--brent", type=Path,
                        default=Path("/tmp").resolve()/"factor-power-classical"/f"libclassical.{ext}")
    args = parser.parse_args()
    brent = args.brent.resolve()
    native = json.loads((PREVIOUS/"classical_build.json").read_text())
    if digest(brent) != native["sha256"][brent.name]:
        raise ValueError("Brent provider differs from the measured release")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    src, target = HERE/"residual_brent.c", out/f"libresidual_brent.{ext}"
    flags = [a for a in native["command"] if a.startswith(("-I", "-L"))]
    command = ["clang", "-O3", "-std=c11", "-fno-vectorize", "-fno-slp-vectorize",
               "-Wall", "-Wextra", "-Werror", "-dynamiclib" if darwin else "-shared",
               "-fPIC", *flags, "-DRESIDUAL_CLASSICAL_DEFAULT="+json.dumps(str(brent)),
               str(src), "-lgmp", "-lpthread", *([] if darwin else ["-ldl"]), "-o", str(target)]
    subprocess.run(command, check=True)
    receipt = dict(command=command, provider=str(brent),
                   sha256={p.name:digest(p) for p in (src, Path(__file__), target, brent)})
    (HERE/"residual_brent_build.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(target, digest(target))


if __name__ == "__main__":
    main()
