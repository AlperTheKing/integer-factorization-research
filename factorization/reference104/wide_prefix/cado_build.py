"""Build the wide probe using the pinned scalar CADO cofactorizer's build commands."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PIN = "692ecb7e62f0f3bdab88ee44cc60b8ded0ea1a1b"

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cado", type=Path, default=Path("/private/tmp/cofactor-facul-01"))
    ap.add_argument("--out", type=Path, default=Path("/private/tmp/qs-wide-cado"))
    args = ap.parse_args()
    src = args.cado / "upstream"
    assert subprocess.check_output(["git", "-C", src, "rev-parse", "HEAD"], text=True).strip() == PIN
    subprocess.run(["git", "-C", src, "diff", "--quiet", "HEAD"], check=True)
    args.out.mkdir(parents=True, exist_ok=True)
    build = args.cado / "build"
    entry = next(r for r in json.loads((build / "compile_commands.json").read_text())
                 if r["file"].endswith("/sieve/ecm/testbench.cpp"))
    compile_cmd = shlex.split(entry["command"])
    build_obj = compile_cmd[compile_cmd.index("-o") + 1]
    obj = str(args.out / "prelude.o")
    compile_cmd[compile_cmd.index("-o") + 1] = obj
    compile_cmd[compile_cmd.index("-c") + 1] = str(HERE / "cado.cpp")
    compile_cmd.insert(1, "-fPIC")
    subprocess.run(compile_cmd, cwd=entry["directory"], check=True)
    libdir = build / "sieve/ecm"
    link_cmd = shlex.split((libdir / "CMakeFiles/testbench.dir/link.txt").read_text())
    link_cmd[link_cmd.index(build_obj)] = obj
    darwin = sys.platform == "darwin"
    output = args.out / ("prelude.dylib" if darwin else "prelude.so")
    link_cmd[link_cmd.index("-o") + 1] = str(output)
    link_cmd.insert(1, "-dynamiclib" if darwin else "-shared")
    subprocess.run(link_cmd, cwd=libdir, check=True)
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    metadata = dict(pin=PIN, source=sha(HERE/"cado.cpp"), library=sha(output),
                    compile=compile_cmd, link=link_cmd, dependencies={
                        str(Path(arg)): sha((libdir / arg).resolve())
                        for arg in link_cmd if arg.endswith((".a",".dylib",".so")) and arg != str(output)
                        and (libdir / arg).is_file()})
    (args.out / "build.json").write_text(json.dumps(metadata, indent=2) + "\n")

if __name__ == "__main__":
    main()
