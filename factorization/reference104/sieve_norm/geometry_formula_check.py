"""Verify the Rust block offsets with an independent decimal-arithmetic oracle."""
import argparse
import ctypes
import hashlib
import json
import subprocess
import tempfile
from decimal import Decimal, ROUND_HALF_UP, localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent


def offsets(da, b, c, half, scale):
    with localcontext() as context:
        context.prec = 80
        length = 2 * half
        sizes = []
        norms = []
        for block in range(32):
            lo = length * block // 32
            hi = length * (block + 1) // 32
            x = Decimal(lo + hi - 1) / 2 - half
            sizes.append(hi - lo)
            norms.append(max(1, abs(da * x**2 + 2 * b * x + c)))
        harmonic = length / sum(size / Decimal(norm) for size, norm in zip(sizes, norms))
        result = []
        for norm in norms:
            shift = scale * (norm / harmonic).ln()
            rounded = int(shift.to_integral_value(rounding=ROUND_HALF_UP))
            result.append(min(6, max(-6, rounded)))
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--object', type=Path, default=Path('/private/tmp/qs-norm-geometry/geometry.o'))
    args = parser.parse_args()
    digest = hashlib.sha256(args.object.read_bytes()).hexdigest()
    base = json.loads((HERE / 'geometry-build.json').read_text())
    assert digest == base['object']
    cases = [
        (17, 3, -2910, 11991, 5),
        (61, 23, 210000, 12101, 7),
        (9, 3, 1, 317, 4),
        (4, 2, 1, 16, 3),
        (2**71+1, 2**69, -(2**94), 12288, 8),
        (2**92+9, 2**90, 2**116+193, 27389, 6),
    ]
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'geometry.dylib'
        subprocess.run(['clang', '-dynamiclib', str(args.object), '-o', str(path)], check=True)
        shift = ctypes.CDLL(str(path)).geometry_offsets
        shift.restype = None
        shift.argtypes = [ctypes.c_double] * 3 + [ctypes.c_uint, ctypes.c_double, ctypes.POINTER(ctypes.c_int8)]
        for case in cases:
            got = (ctypes.c_int8 * 32)()
            shift(*case, got)
            expected = offsets(*case)
            assert list(got) == expected, (case, list(got), expected)
            rows.append(dict(coefficients_and_controls=case, offsets=expected))
    observed = {shift for row in rows for shift in row['offsets']}
    assert -6 in observed and 6 in observed and 0 in observed
    result = dict(object_sha256=digest, offsets_checked=len(rows) * 32, cases=rows)
    (HERE / 'geometry-formula-check.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
