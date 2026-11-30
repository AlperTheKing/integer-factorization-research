"""Compile the pinned driver's direct arm with only its factor call replaced."""
import json
import os
from pathlib import Path
import subprocess

from run import A4, DRIVER, HERE, PREVIOUS, RUST
from sequence_build import digest

BUILD = Path("/tmp").resolve() / "factor-power-sequence" / "smooth28"
BINARY = BUILD / "driver_smooth28"


def main():
    cfg = json.loads((PREVIOUS / "residue_driver_build.json").read_text())
    hashes = cfg["sha256"]
    base = DRIVER.with_name("driver.c")
    header = PREVIOUS / "residue_driver_search.h"
    assert digest(base) == hashes["generated_driver.c"] and digest(header) == hashes[header.name]
    assert digest(DRIVER) == hashes[DRIVER.name]
    original = header.read_text()
    call = "fmpz_factor(fac, base);"
    assert original.count(call) == 1
    BUILD.mkdir(parents=True, exist_ok=True)
    copy = BUILD / "driver.c"
    copy.write_bytes(base.read_bytes())
    adapted = BUILD / header.name
    adapted.write_text('#include "flint_smooth28.h"\n' +
                       original.replace(call, "smooth28_complete(fac, base);"))
    cmd = list(cfg["command"])
    assert cmd[-1] == str(DRIVER) and cmd.count(str(base)) == 1
    cmd[cmd.index(str(base))] = str(copy)
    cmd[-1] = str(BINARY)
    cmd.insert(1, "-I" + str(HERE))
    subprocess.run(cmd, check=True)
    # One tiny product and a larger perfect power cover vector scaling and A4 wiring.
    p, q = 1000003, 1000033
    vectors = ({3:3, 7:1}, {3:1, p:3, q:3}, {2:5, 11:2})
    from math import prod
    data = "".join(f"{prod(x**e for x,e in v.items()):x}\n" for v in vectors)
    done = subprocess.run([str(BINARY), "direct", "1", str(RUST), str(A4)],
                          input=data, capture_output=True, text=True, check=True, timeout=5, env=os.environ)
    _, *rows, _ = done.stdout.splitlines()
    for line, v in zip(rows, vectors, strict=True):
        fields = line.split("\t")
        assert fields[8] == ",".join(f"{x:x}^{e}" for x, e in sorted(v.items()))
        assert int(fields[7]) == len(v)
    paths = [Path(__file__), HERE / "flint_smooth28.h", BINARY, DRIVER]
    receipt = dict(command=cmd, sha256={p.name:digest(p) for p in paths},
                   shared_source_sha256=digest(copy), generated_header_sha256=digest(adapted),
                   smoke_vectors=len(rows))
    (HERE / "flint_smooth28_build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(BINARY, digest(BINARY))


if __name__ == "__main__":
    main()
