"""Build a separate driver for bounded residual search and complete fallback."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from driver_build import HERE, digest
from hybrid_build import NEW as HYBRID

OUT = Path("/private/tmp/factor-power-residue")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--source", type=Path, default=HYBRID)
    args = parser.parse_args()
    out = args.out.resolve()
    src = args.source.resolve() / "driver.c"
    if out in (src.parent, HERE, Path("/private/tmp/factor-power")):
        parser.error("use a build directory distinct from both drivers and sources")
    manifest = json.loads((HERE/"hybrid_build.json").read_text())
    assert digest(src) == manifest["sha256"]["generated_driver.c"]
    out.mkdir(exist_ok=True, parents=True)
    target = out/"driver.c"
    shutil.copyfile(src, target)
    patch = HERE/"residue_driver.patch"
    subprocess.run(["patch", "-s", "-p0", "-i", patch], cwd=out, check=True)
    cmd = manifest["command"][:]
    a = next(i for i,path in enumerate(cmd) if Path(path).name=="driver.c")
    cmd[a] = str(target)
    cmd[cmd.index("-o")+1] = str(out/"driver")
    subprocess.run(cmd, check=True)
    sha = {p.name:digest(p) for p in (patch,HERE/"residue_driver_search.h", Path(__file__),out/"driver")}
    sha["generated_driver.c"] = digest(target)
    (HERE/"residue_driver_build.json").write_text(json.dumps(dict(command=cmd,sha256=sha,
        frozen_hybrid_manifest=digest(HERE/"hybrid_build.json")),indent=2)+"\n")
    print(out/"driver")


if __name__ == "__main__":
    main()
