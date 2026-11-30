"""Exercise all five routes through the unchanged complete factoring driver."""
from collections import Counter
import json
import math
import os
from pathlib import Path
import subprocess
import sys

from build import HERE, OUT, PREVIOUS, SUFFIX, digest

sys.path.insert(0, str(PREVIOUS))
from run import DRIVER, RUST, A4


def main():
    primary, raw, residual = [OUT / f"lib{x}.{SUFFIX}" for x in
                              ("dispatch", "dispatch_raw", "dispatch_residual")]
    arms = (("res1", primary), ("res2", primary), ("resimage", primary),
            ("res1", raw), ("res1", residual))
    examples = [
        ({3: 13, 7: 1, 11: 1, 65537: 13}, {0: 77, 2: 231, 3: 231, 4: 77}),
        ({3: 13, 1000003: 1, 1000033: 13}, {2: 3, 3: 3, 4: 1000003}),
        ({3: 130, 1000003: 1}, {2: 3, 3: 3, 4: 1000003}),
        ({17: 60}, {m: 0 for m in range(5)}),
    ]
    for factors, _ in examples:
        for p in factors:
            assert p >= 2 and all(p % d for d in range(2, math.isqrt(p) + 1))
    nums = [math.prod(p**e for p, e in factors.items()) for factors, _ in examples]
    inp = "".join(f"{n:x}\n" for n in nums)
    counts = Counter()
    for mode, (selector, lib) in enumerate(arms):
        for cap in (1, 2):
            child = subprocess.run([str(DRIVER), selector, str(cap), str(RUST), str(A4)],
                                   env={**os.environ, "RESIDUE_LIB": str(lib), "PROBE_ROTATION_SEED": "113"},
                                   input=inp, text=True, capture_output=True, check=True, timeout=30)
            setup, *rows, rss = child.stdout.splitlines()
            assert setup.startswith("setup\t") and rss.startswith("rss\t") and not child.stderr
            for n, (factors, expected), line in zip(nums, examples, rows, strict=True):
                tag, _, _, _, _, _, exp, checks, vec, attempt, hx, _, pieces = line.split("\t")
                assert tag == "row" and vec == ",".join(f"{p:x}^{e}" for p, e in sorted(factors.items()))
                assert int(checks) == len(factors) and int(exp) == math.gcd(*factors.values())
                assert int(attempt) == (n.bit_length() >= 192 and int(exp) == 1)
                d = int(hx, 16)
                assert bool(d) == bool(int(pieces)) and (not d or 1 < d < n and n % d == 0)
                if mode in expected:
                    assert d == expected[mode], (mode, cap, hx, expected)
                    counts["prescribed_divisor"] += 1
                counts["complete_requests"] += 1
                counts["A4_checks"] += int(checks)
    receipt = dict(counts=counts, sha256={p.name: digest(p) for p in
                                        (DRIVER, RUST, A4, primary, raw, residual, Path(__file__))})
    (HERE / "driver_check.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(dict(counts))


if __name__ == "__main__":
    main()
