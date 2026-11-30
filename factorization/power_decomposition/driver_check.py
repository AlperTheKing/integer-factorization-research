"""Check the complete driver on known factorizations, repeated inputs, and A4 rejection."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
DRIVER = Path("/private/tmp/factor-power/driver")
RUST = Path("/private/tmp/power-decomposition/libpp_rust.dylib")
A4 = Path("/private/tmp/pairproof-a4-01/liba4pair.dylib")
METHODS = ("direct", "parifull", "flint", "pari", "rust0", "rust1")


def main():
    fs = [{}, {2: 1}, {3: 1}, {2: 6}, {2: 11, 3: 13}, {2: 8, 3: 12},
          {3: 2, 5: 6, 17: 10}, {13: 6, 17: 6}, {1009: 24},
          {1009: 24, 1013: 18}, {1009: 24, 1013: 17}, {65537: 37},
          {65537: 23, 1009: 23}]
    # Two consecutive calls on the same candidate must each perform all A4 checks.
    fs += [fs[-1], {}, {1009: 24}]
    payload = "".join(format(math.prod(p**e for p, e in v.items()), "x") + "\n" for v in fs)
    counts = dict(requests=0, decisions=0, forced_rejections=0, invalid_fields=0)
    with tempfile.TemporaryDirectory() as temp:
        # Zero is a composite verdict; -1 is a verifier failure. Neither is accepted.
        for forced in (0, -1):
            dso = Path(temp) / f"reject{forced}.dylib"
            proc = subprocess.run(["clang", "-x", "c", "-dynamiclib", "-", "-o", dso],
                                  input=f"int a4pair_mpz(const void *p) {{(void)p;return {forced};}}\n",
                                  text=True, check=True)
            for method in METHODS:
                p = subprocess.run([DRIVER, method, "1", RUST, dso], input="2\n",
                                   text=True, capture_output=True)
                assert p.returncode != 0 and "A4 rejected" in p.stderr and "row\t" not in p.stdout
                counts["forced_rejections"] += 1
        for method in METHODS:
            for workers in ("1", "2"):
                args = [DRIVER, method, workers, RUST, A4]
                proc = subprocess.run(args, input=payload, text=True, capture_output=True, check=True)
                output = proc.stdout.splitlines()
                assert len(output) == len(fs) + 2 and output[0].startswith("setup\t")
                assert output[-1].startswith("rss\t")
                for parts, line in zip(fs, output[1:-1]):
                    tag, wall, cpu, stage, factor, a4, exponent, calls, vector = line.split("\t")
                    assert tag == "row" and int(wall) >= int(stage) + int(factor) + int(a4)
                    assert int(cpu) >= 0 and int(calls) == len(parts)
                    expected = ",".join(f"{p:x}^{parts[p]}" for p in sorted(parts))
                    assert vector == expected
                    maximum = math.gcd(*parts.values()) if parts else 1
                    assert int(exponent) == (1 if method in ("direct", "parifull") else maximum)
                    counts["requests"] += 1
                    counts["decisions"] += int(calls)
            for invalid in ("0", "-7", "xy", ""):
                p = subprocess.run([DRIVER, method, "1", RUST, A4], input=invalid+"\n",
                                   text=True, capture_output=True)
                assert p.returncode and "bad positive" in p.stderr
                counts["invalid_fields"] += 1
    data = dict(**counts, methods=METHODS,
                sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in (DRIVER, RUST, A4, Path(__file__))})
    (HERE/"driver_check.json").write_text(json.dumps(data, indent=2)+"\n")
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
