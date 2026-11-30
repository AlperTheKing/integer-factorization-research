"""Apply the dispatch patch to the frozen driver in a separate build directory."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from driver_build import HERE, OUT, digest

NEW = Path("/private/tmp/factor-power-hybrid")
ORIGINAL = "d7ed287529bd9a04559d63efac00b89c53e87feec1af0140a5da957b9dc93c88"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=NEW)
    args = p.parse_args()
    out = args.out.resolve()
    if out in (HERE, OUT.resolve()):
        p.error("use a build directory distinct from the source and first driver")
    out.mkdir(exist_ok=True, parents=True)
    initial = json.loads((HERE/"driver_build.json").read_text())
    for file in ("driver.c", "driver.h", "pari_stage.c"):
        assert digest(HERE/file) == initial["sha256"][file]
    assert initial["sha256"]["driver.c"] == ORIGINAL
    native = out/"driver.c"
    shutil.copyfile(HERE/"driver.c", native)
    patch = HERE/"hybrid.patch"
    subprocess.run(["patch", "-s", "-p0", "-i", patch], cwd=out, check=True)
    args = initial["command"][:]
    # Reuse the recorded native reference build, including its library selection.
    a = next(i for i,path in enumerate(args) if Path(path).name == "driver.c")
    b = next(i for i,path in enumerate(args) if Path(path).name == "pari_stage.c")
    args[a] = str(native)
    args[b] = str(HERE/"pari_stage.c")
    args.insert(1, "-I" + str(HERE))
    args[args.index("-o") + 1] = str(out/"driver")
    subprocess.run(args, check=True)
    sha = {p.name:digest(p) for p in (patch, HERE/"hybrid_build.py", out/"driver")}
    sha["generated_driver.c"] = digest(native)
    sha["original_driver.c"] = ORIGINAL
    data = dict(command=args, sha256=sha, frozen_native_manifest=digest(HERE/"driver_build.json"))
    (HERE/"hybrid_build.json").write_text(json.dumps(data,indent=2)+"\n")
    print(out/"driver")


if __name__ == "__main__":
    main()
