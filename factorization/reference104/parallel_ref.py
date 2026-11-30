"""Build strict total-thread-cap native references from a hybrid_range_build manifest."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import shutil

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wide_build", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("grid", type=Path, help="the trained 72–104-bit siqs.tuning file")
    args = parser.parse_args()
    wide, out = args.wide_build.resolve(), args.out.resolve()
    manifest = json.loads((wide/"build.json").read_text())
    out.mkdir(exist_ok=True)
    (out/"grid").mkdir(exist_ok=True)
    shutil.copyfile(args.grid, out/"grid/siqs.tuning")
    source = HERE/"parallel_ref.c"
    commands = []
    artifacts = {}
    for original, local in [("stock","stock"),("combined","retained"),("mainline","msiqs")]:
        cmd = next(c.copy() for c in manifest["commands"] if c[-1].endswith("/"+original+".dylib"))
        cmd[cmd.index("-Wl,-exported_symbol,_range_factor")] = "-Wl,-exported_symbol,_parallel_factor"
        pos = next(i for i,c in enumerate(cmd) if c.endswith("/hybrid_range_adapter.c"))
        cmd[pos] = str(source)
        if local == "msiqs":
            msiqs = Path(next(c for c in cmd if c.endswith("/siqs.c"))).parent
            rev = subprocess.check_output(["git","-C",msiqs,"rev-parse","HEAD"],text=True).strip()
            if rev != manifest["msiqs"]:
                raise RuntimeError("msiqs checkout differs from reference manifest")
            subprocess.run(["git","-C",msiqs,"diff","--quiet","HEAD"],check=True)
            cmd[pos:pos] = ["-DPSIQS","-pthread"]
        else:
            archive = next(c for c in cmd if c.endswith(".a"))
            if sha(archive) != manifest["input_archives"][0 if local=="stock" else 1]:
                raise RuntimeError(f"changed {local} archive")
        cmd[-1] = str(out/(local+".dylib"))
        commands.append(cmd)
    cmd = next(c.copy() for c in manifest["commands"] if c[-1].endswith("/runner"))
    pos = next(i for i,c in enumerate(cmd) if c.endswith("/hybrid_range_service.c"))
    cmd[pos:pos+2] = [str(source)]
    cmd[-1] = str(out/"runner")
    commands.append(cmd)
    for cmd in commands:
        subprocess.run(cmd, check=True)
        artifacts[Path(cmd[-1]).name] = sha(cmd[-1])
    info = dict(grid_sha256=sha(args.grid), msiqs=manifest["msiqs"], input_archives=manifest["input_archives"],
                source_sha256=sha(source), commands=commands, binaries=artifacts,
                output="cap n_hex p_hex q_hex wall_ns process_cpu_ns fallback api_threads",
                cap="Includes coordinator. Cap 2 maps to serial for msiqs. TIFA and FLINT caps include caller. Explicit msiqs2plus allows two sieve workers plus coordinator for nominal cap 2.")
    (out/"build.json").write_text(json.dumps(info,indent=2)+"\n")


if __name__=="__main__":
    main()
