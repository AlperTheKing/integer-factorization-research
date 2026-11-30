"""Compile the resident scalar search runner with the existing solver build."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("solver_build", type=Path, help="directory containing solver-build.json")
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    manifest = (args.solver_build / "solver-build.json").resolve()
    source = json.loads(manifest.read_text())
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    commands = []
    cc = source["commands"][0]
    for name, path in (("solver_pari", HERE.parent / "pairproof/solver_pari.c"),
                       ("solver_native", HERE.parent / "pairproof/solver_native.c"),
                       ("engine_provider", HERE / "engine_provider.c")):
        if name != "engine_provider":
            expected = next(h for p,h in source["sha256"].items() if Path(p).name == path.name)
            if digest(path) != expected:
                raise ValueError(f"mismatched solver implementation {path}")
        commands.append([*cc[:cc.index("-c")], "-c", str(path), "-o", str(output / (name + ".o"))])
    rust = source["commands"][-1]
    link_start = next(i for i,arg in enumerate(rust) if arg.endswith("solver.rs"))
    link_tail = next(i for i,arg in enumerate(rust) if arg.endswith("libpari.a"))
    commands.append([*rust[:link_start], str(HERE / "engine.rs"),
                     *["-Clink-arg=" + command[-1] for command in commands],
                     *rust[link_tail:rust.index("-o")], "-o", str(output / "runner")])
    for command in commands:
        subprocess.run(command, check=True)
    files = [manifest, HERE/"engine.rs", HERE/"engine_provider.c", Path(__file__).resolve(), output/"runner"]
    record = {"commands": commands, "sha256": {str(p): digest(p) for p in files},
              "rustc": subprocess.check_output(["rustc", "--version"], text=True).strip()}
    (output / "engine-build.json").write_text(json.dumps(record,indent=2)+"\n")


if __name__ == "__main__":
    main()
