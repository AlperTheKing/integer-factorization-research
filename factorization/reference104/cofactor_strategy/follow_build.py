"""Rebuild the frozen engine with a separate serial retained-general fallback."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
BASE_SOURCE = "fc3536e5f2f0609653cd01ac94d5be8718fba686c70c82155e9a295b2941a2c3"
BASE_PROVIDER = "902610fe762e46c29b51abd1961e7b928981fe893106be7e566e2be836da83fc"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path, help="original engine build directory")
    parser.add_argument("out", type=Path, help="separate output directory")
    args = parser.parse_args()
    original = args.frozen.resolve()
    out = args.out.resolve()
    if out == original or out == HERE:
        parser.error("choose a separate output directory")
    out.mkdir(parents=True, exist_ok=True)
    manifest = original/"engine-build.json"
    base = json.loads(manifest.read_text())
    hashes = {Path(p).name: h for p,h in base["sha256"].items()}
    source = HERE/"engine.rs"
    if digest(source) != BASE_SOURCE or digest(HERE/"engine_provider.c") != BASE_PROVIDER:
        raise ValueError("original engine sources differ from the frozen build")
    if digest(original/"runner") != hashes["runner"] or hashes["engine.rs"] != BASE_SOURCE:
        raise ValueError("original engine build does not match its manifest")
    if subprocess.check_output(["rustc","--version"],text=True).strip() != base["rustc"]:
        raise ValueError("use the compiler recorded in the base engine manifest")
    # The supplementary source is created only under out. patch enforces hunk context.
    generated = out/"follow_engine.rs"
    generated.write_bytes(source.read_bytes())
    patch = HERE/"follow-general.patch"
    subprocess.run(["patch", "-s", str(generated)], input=patch.read_bytes(), check=True, cwd=out)
    previous_commands = base["commands"]
    commands = []
    local_c_sources = {"solver_pari.c": HERE.parent/"pairproof"/"solver_pari.c",
                       "solver_native.c": HERE.parent/"pairproof"/"solver_native.c",
                       "engine_provider.c": HERE/"engine_provider.c"}
    for old in previous_commands[:-1]:
        name = Path(old[old.index("-c")+1]).name
        commands.append([*old[:old.index("-c")+1], str(local_c_sources[name]), "-o", str(out/Path(old[-1]).name)])
    old = previous_commands[-1]
    new = []
    for word in old:
        if word.endswith("/engine.rs"):
            word = str(generated)
        elif word.startswith("-Clink-arg=") and word.endswith(".o"):
            word = "-Clink-arg=" + str(out/Path(word).name)
        new.append(word)
    new[-1] = str(out/"runner")
    commands.append(new)
    for command in commands:
        subprocess.run(command,check=True)
    tracked = [*local_c_sources.values(), manifest, original/"runner", source, patch, generated,
               Path(__file__).resolve(), out/"runner"]
    record = {"commands":commands, "rustc":base["rustc"], "sha256":{str(p):digest(p) for p in tracked}}
    (out/"follow-build.json").write_text(json.dumps(record,indent=2)+"\n")


if __name__ == "__main__":
    main()
