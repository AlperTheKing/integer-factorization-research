"""Generate disjoint benchmark products and independently certify their labels."""
import math
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "allrelations104"))
sys.path.insert(0, str(HERE.parent / "smooth_adaptive"))
from trace_check_atoms import Pari
from study import save_rows
from panel_paths import PARI_LIB

SEEDS = {"first": 2315071, "repeat": 2315297}
SHORT_WIDTHS = (64, 80, 96, 112)
LONG_WIDTHS = (256, 1024, 2048)
SHORT = ("uniform", "balanced", "prime", "square-neighbor", "prime-square", "composite-cube", "composite-sixth")
LONG = ("long-prime-base", "long-composite-base", "long-exponent-mismatch")


def root_floor(n, k):
    lo, hi = 1, 1 << ((n.bit_length() + k - 1) // k)
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if mid**k <= n:
            lo = mid
        else:
            hi = mid
    return hi if hi**k <= n else lo


def prime_in(lo, hi, rng, oracle):
    first = max(lo // 2, 1)
    last = (hi - 1) // 2
    if first > last:
        return None
    for _ in range(1024):
        n = 2 * rng.randint(first, last) + 1
        if n >= lo and oracle.lib.isprime(oracle.lib.strtoi(str(n).encode())):
            return n
    return None


def semiprime_in(lo, hi, rng, oracle, balanced):
    half = max(2, (hi.bit_length() + 1) // 2)
    for _ in range(200):
        pbits = half if balanced else rng.randint(max(2, half//2), half)
        p = prime_in(1 << (pbits-1), (1 << pbits)-1, rng, oracle)
        if p:
            qlo, qhi = (lo+p-1)//p, hi//p
            if balanced:
                qlo, qhi = max(qlo, 1 << (half-1)), min(qhi, (1 << half)-1)
            q = prime_in(qlo, qhi, rng, oracle)
            if q and q != p:
                return {p: 1, q: 1}
    raise ArithmeticError("no composite base sampled")


def make_input(width, family, idx, rng, oracle):
    lo, hi = 1 << (width-1), (1 << width)-1
    if family == "uniform":
        n = rng.randrange(lo, hi+1)
        return n, dict(oracle.factors(n))
    if family == "square-neighbor":
        sign = 1 if idx % 2 else -1
        lower = math.isqrt(lo - sign - 1) + 1
        upper = math.isqrt(hi - sign)
        n = rng.randint(lower, upper)**2 + sign
        return n, dict(oracle.factors(n))
    if family in LONG:
        def prime_bits(b):
            p = prime_in(1 << (b-1), (1 << b)-1, rng, oracle)
            if p is None:
                raise ArithmeticError("failed to sample a prime")
            return p
        ps = [prime_bits(23)] if family == LONG[0] else [prime_bits(17), prime_bits(23)]
        base = math.prod(ps)
        exponent = 1
        while (base**exponent).bit_length() < width:
            exponent += 1
        factors = dict.fromkeys(ps, exponent)
        if family == LONG[2]:
            factors[ps[0]] += 1
    else:
        exponent = {"prime":1, "balanced":1, "prime-square":2, "composite-cube":3,
                    "composite-sixth":6}[family]
        lower = root_floor(lo-1, exponent) + 1
        upper = root_floor(hi, exponent)
        if family in ("prime", "prime-square"):
            p = prime_in(lower, upper, rng, oracle)
            if p is None:
                raise ArithmeticError("failed to sample a prime")
            factors = {p: exponent}
        else:
            factors = dict.fromkeys(semiprime_in(lower, upper, rng, oracle, family=="balanced"), exponent)
    return math.prod(p**e for p,e in factors.items()), factors


def generate():
    oracle = Pari(PARI_LIB)
    seen = set()
    try:
        for panel, seed in SEEDS.items():
            rows = []
            for width in SHORT_WIDTHS + LONG_WIDTHS:
                for family in (SHORT if width in SHORT_WIDTHS else LONG):
                    for i in range(5):
                        rng = random.Random(f"decompose-v1/{seed}/{width}/{family}/{i}")
                        for _ in range(1000):
                            stack = oracle.lib.get_avma()
                            try:
                                n, parts = make_input(width, family, i, rng, oracle)
                                assert math.prod(p**e for p,e in parts.items()) == n
                                assert all(oracle.lib.isprime(oracle.lib.strtoi(str(p).encode())) for p in parts)
                            finally:
                                oracle.lib.set_avma(stack)
                            if n not in seen:
                                break
                        else:
                            raise ValueError("failed to obtain a new input")
                        assert width <= n.bit_length() <= width + 56
                        if width in SHORT_WIDTHS:
                            assert n.bit_length() == width
                        seen.add(n)
                        rows.append(dict(id=f"{panel}-{width}-{family}-{i}",role="formal" if i < 4 else "warm",
                            width=width,bits=n.bit_length(),family=family,n_hex=f"{n:x}",
                            max_exponent=math.gcd(*parts.values()),
                            factors=",".join(f"{p:x}^{e}" for p,e in sorted(parts.items()))))
            save_rows(HERE / f"{panel}_inputs.tsv.gz", rows)
            print(panel, len(rows), len(seen), flush=True)
    finally:
        oracle.lib.pari_close()


if __name__ == "__main__":
    generate()
