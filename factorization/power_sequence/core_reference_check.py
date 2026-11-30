"""Check the stock core adapter against independent known prime factorizations."""
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

from core_reference_build import LIB
from run import A4, DRIVER, HERE, RUST
from sequence_build import digest


def small_factors(n):
    out = {}
    p = 2
    while p*p <= n:
        while n % p == 0:
            n //= p
            out[p] = out.get(p, 0) + 1
        p += 1
    if n > 1:
        out[n] = 1
    return out


def case(parts):
    n = math.prod(p**e for p, e in parts.items())
    u = math.prod(p for p, e in parts.items() if e % 2)
    single = math.prod(p for p, e in parts.items() if e == 1)
    d = next((d for d in (single, u, math.isqrt(n) if u == 1 else 0) if 1 < d < n), 0)
    vector = ",".join(f"{p:x}^{e}" for p, e in sorted(parts.items()))
    return n, d, vector, math.gcd(*parts.values()) if parts else 1


def main():
    pins = json.loads((HERE / "core_reference_build.json").read_text())
    assert digest(LIB) == pins["sha256"][LIB.name] and digest(DRIVER) == pins["sha256"][DRIVER.name]
    small = [case(small_factors(i)) for i in range(1, 4097)]
    # Distinct tiny primes keep the check independent of factoring difficulty.
    structured = [case({101:1, 107:k, 109:k}) for k in (16, 17, 30, 31)]
    structured += [case({101:1, 103:1, 107:k, 109:k}) for k in (16, 17)]
    structured += [case({101:22, 103:31}), case({101:20, 103:22}),
                   case({p:1 for p in range(2, 167) if small_factors(p) == {p:1}})]
    cases = small + structured
    with tempfile.TemporaryDirectory(prefix="core-reference-check-") as tmp:
        check = Path(tmp) / "check"
        flags = [s for s in pins["command"] if s.startswith(("-I", "-L"))]
        pari = next(Path(s[2:]).parent / "lib" / "libpari.a" for s in flags if
                    s.startswith("-I") and (Path(s[2:]) / "pari" / "pari.h").exists())
        # The standalone fixture links the same adapter source and stock single-engine archive.
        cmd = ["clang", "-std=c11", "-O2", *flags, str(HERE / "core_reference_check.c"),
               str(HERE / "core_reference.c"), str(pari), "-lgmp", "-lm", "-o", str(check)]
        subprocess.run(cmd, check=True)
        data = "".join(f"{n:x} {d:x}\n" for n, d, _, _ in cases)
        actual = subprocess.check_output([str(check)], input=data, text=True, timeout=30)
        assert int(actual) == len(cases)
    # Also load the actual DSO in the pinned production executable.
    calls = 0
    for cap in (1, 2):
        data = "".join(f"{n:x}\n" for n, _, _, _ in structured)
        proc = subprocess.run([str(DRIVER), "res1", str(cap), str(RUST), str(A4)],
                              input=data, text=True, capture_output=True, check=True, timeout=30,
                              env=dict(os.environ, RESIDUE_LIB=str(LIB)))
        first, *rows, last = proc.stdout.splitlines()
        assert first.startswith("setup\t") and last.startswith("rss\t")
        for row, (n, d, vector, exponent) in zip(rows, structured, strict=True):
            fields = row.split("\t")
            attempted = n.bit_length() >= 192 and exponent == 1
            assert fields[0] == "row" and fields[8] == vector and int(fields[7]) == len(vector.split(","))
            assert int(fields[6]) == exponent and int(fields[9]) == attempted
            assert int(fields[10], 16) == (d if attempted else 0)
            calls += int(fields[7])
    record = dict(direct_oracle_inputs=len(cases), exhaustive_range=[1, 4096],
                  full_driver_inputs_per_cap=len(structured), worker_caps=[1, 2], final_a4_calls=calls,
                  DSO_sha256=digest(LIB), driver_sha256=digest(DRIVER), stock_archive_sha256=digest(pari))
    (HERE / "core_reference_check.json").write_text(json.dumps(record, indent=2) + "\n")
    print(record)


if __name__ == "__main__":
    main()
