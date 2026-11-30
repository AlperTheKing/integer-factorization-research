"""Build a stock-FLINT leaf option in the pinned complete factorization host."""
import json
from math import prod
import os
from pathlib import Path
import subprocess

from inputs import HERE, PREVIOUS, STUDY
from completion_run import DRIVER, RUST, A4
from sequence_build import digest

OUT = Path("/tmp").resolve() / "factor-power-dispatch/flint-leaf"
BINARY = OUT / "driver_residual_flint"


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"unexpected native driver at {old!r}")
    return source.replace(old, new)


def build():
    receipt = json.loads((PREVIOUS/"residue_driver_build.json").read_text())
    source = DRIVER.with_name("driver.c")
    header = PREVIOUS/"residue_driver_search.h"
    assert digest(source) == receipt["sha256"]["generated_driver.c"]
    assert digest(header) == receipt["sha256"][header.name] and digest(DRIVER) == receipt["sha256"]["driver"]
    OUT.mkdir(parents=True, exist_ok=True)
    s = once(source.read_text(), 'else if (!strcmp(argv[1], "hrust"))',
             'else if (!strcmp(argv[1], "res1flint")) { method = RUST1; search.method = R1; }\n'
             '    else if (!strcmp(argv[1], "hrust"))')
    s = once(s, 'factor_split(&items, n, divisor, rust, &jobs)', 'factor_split(&items, n, divisor, rust, &jobs, !hybrid)')
    h = once(header.read_text(), "mpz_srcptr n, rust_stage_fn rust)", "mpz_srcptr n, rust_stage_fn rust, int flint_leaves)")
    h = once(h, "if (degree == 1) {", "if (degree == 1 && !flint_leaves) {")
    h = once(h, "fmpz_set_mpz(f, base);", "fmpz_set_mpz(f, degree == 1 ? n : base);")
    h = once(h, "rust_stage_fn rust, unsigned *jobs)", "rust_stage_fn rust, unsigned *jobs, int flint_leaves)")
    h = once(h, "factor_piece(&first, divisor, rust)", "factor_piece(&first, divisor, rust, flint_leaves)")
    h = once(h, "factor_piece(&second, residual, rust)", "factor_piece(&second, residual, rust, flint_leaves)")
    host, helper = OUT/"driver.c", OUT/header.name
    host.write_text(s)
    helper.write_text(h)
    cmd = list(receipt["command"])
    assert cmd[-1] == str(DRIVER)
    cmd[cmd.index(str(source))], cmd[-1] = str(host), str(BINARY)
    subprocess.run(cmd, check=True)

    residual = OUT.parent/"libdispatch_residual.dylib"
    old = json.loads((HERE/"build.json").read_text())["sha256"]
    assert old[residual.name] == digest(residual)
    vectors = [{3: 1}, {3: 2, 5: 1}, {65537: 15}, {3: 1, 7: 1, 65537: 12},
               {2: 1, 65537: 8, 100003: 8}, {2**521-1: 1}]
    operands = [prod(p**e for p,e in v.items()) for v in vectors]
    data = "".join(f"{n:x}\n" for n in operands)
    env = {**os.environ, "RESIDUE_LIB": str(residual), "PROBE_ROTATION_SEED": "991"}
    rows = {}
    for name, program, token in (("standard", DRIVER, "res1"), ("flint", BINARY, "res1flint"),
                                  ("unchanged", BINARY, "res1")):
        res = subprocess.run([str(program), token, "1", str(RUST), str(A4)], input=data, text=True,
                             capture_output=True, env=env, check=True, timeout=10)
        rows[name] = [line.split("\t") for line in res.stdout.splitlines()[1:-1]]
        assert len(rows[name]) == len(vectors)
        for row,v in zip(rows[name], vectors, strict=True):
            assert row[8] == ",".join(f"{p:x}^{e}" for p,e in sorted(v.items())) and int(row[7]) == len(v)
    for a,b,c in zip(*rows.values(), strict=True):
        assert a[6:11] == b[6:11] == c[6:11] and a[12] == b[12] == c[12]
    patterns = {(int(r[9]), bool(int(r[10],16))) for r in rows["flint"]}
    assert patterns == {(0,False), (1,True), (1,False)}
    files = (Path(__file__).resolve(), source, header, host, helper, BINARY, DRIVER, RUST, A4, residual)
    out = dict(command=cmd, sha256={str(f):digest(f) for f in files}, smoke_inputs=len(vectors),
               checked_vectors=len(vectors)*3, exercised_probe_states=sorted(patterns), binary=str(BINARY))
    (HERE/"flint_leaf_build.json").write_text(json.dumps(out, indent=2) + "\n")
    print(BINARY, digest(BINARY), "validated", len(vectors)*3, "complete vectors")


if __name__ == "__main__":
    build()
