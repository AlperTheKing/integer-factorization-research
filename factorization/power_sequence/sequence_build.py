"""Build the scalar composition with pinned native zero-hint probes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "power_decomposition"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    suffix = "dylib" if platform.system() == "Darwin" else "so"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("/tmp").resolve() / "factor-power-sequence")
    parser.add_argument("--image", type=Path, default=Path("/tmp").resolve() / "power-decomposition" / ("libpp_hidden." + suffix))
    parser.add_argument("--brent", type=Path, default=Path("/tmp").resolve() / "factor-power-classical" / ("libclassical." + suffix))
    args = parser.parse_args()
    providers = {"image": args.image.resolve(), "brent": args.brent.resolve()}
    for key, manifest in [("image", "residue_build.json"), ("brent", "classical_build.json")]:
        path = providers[key]
        expected = json.loads((PREVIOUS / manifest).read_text())["sha256"][path.name]
        if digest(path) != expected:
            raise ValueError(f"provider differs from its build receipt: {path}")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    src = HERE / "sequence.rs"
    target = out / ("libsequence." + suffix)
    env = {**os.environ, **{"SEQUENCE_DEFAULT_" + k.upper(): str(v) for k,v in providers.items()}}
    command = ["rustc", "--edition=2021", "--crate-type=cdylib", "-C", "opt-level=3",
               "-C", "panic=abort", "-C", "target-cpu=generic", "-C", "no-vectorize-loops",
               "-C", "no-vectorize-slp", str(src), "-o", str(target)]
    subprocess.run(command, env=env, check=True)
    paths = [src, Path(__file__), target, *providers.values()]
    receipt = dict(command=command, compiler=subprocess.check_output(["rustc", "-V"], text=True).strip(),
                   providers={k:str(v) for k,v in providers.items()},
                   sha256={p.name:digest(p) for p in paths})
    (HERE / "sequence_build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(target, receipt["sha256"][target.name])


if __name__ == "__main__":
    main()
