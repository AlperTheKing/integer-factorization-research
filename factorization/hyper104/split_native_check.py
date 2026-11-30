"""Check the compiled bounded search through its C ABI on generated prime pairs."""
import argparse
import ctypes
import hashlib
import math
import random
import subprocess
import sys
import tempfile
from collections import Counter
from itertools import combinations
from pathlib import Path


# Test-only accessor in a temporary copy of the production crate. The C ABI
# solver is unchanged. Check strict order before converting lists to bitsets.
WHEEL_BRIDGE = b"""
#[no_mangle]
pub unsafe extern "C" fn qa_wheel_masks(n: u32, scale: u32, out: *mut u64) -> bool {
    for origin in 0..77u32 {
        let found = wheel(77).offsets(n as u128, origin as u64, scale);
        if found.windows(2).any(|pair| pair[0] >= pair[1]) {
            return false;
        }
        let mut mask = 0u128;
        for residue in found {
            if residue >= 77 { return false; }
            mask |= 1u128 << residue;
        }
        let index = (origin * 2) as usize;
        unsafe {
            *out.add(index) = mask as u64;
            *out.add(index + 1) = (mask >> 64) as u64;
        }
    }
    true
}
"""


def check_absolute_wheel(dylib):
    # Direct x*y and x+y tables permit nonunit factors and products.
    m = 77
    full = (1 << m)-1
    possible = [set() for _ in range(m)]
    for x in range(m):
        for y in range(m):
            possible[x*y % m].add((x+y) % m)
    lib = ctypes.CDLL(str(dylib.resolve()))
    read_masks = lib.qa_wheel_masks
    read_masks.argtypes = [ctypes.c_uint32, ctypes.c_uint32,
                           ctypes.POINTER(ctypes.c_uint64)]
    read_masks.restype = ctypes.c_bool
    observed = (ctypes.c_uint64 * (2*m))()
    counts = Counter()
    for n, sums in enumerate(possible):
        for scale in range(1,m):
            if math.gcd(scale,m) != 1:
                continue
            assert read_masks(n, scale, observed)
            # At origin k*scale, solving for j is a cyclic shift by -k
            # of the directly enumerated admissible index mask at origin 0.
            base = sum(1 << j for j in range(m) if scale*j % m in sums)
            for k in range(m):
                origin = k*scale % m
                expected = ((base >> k) | (base << (m-k))) & full
                result = observed[2*origin] | (observed[2*origin+1] << 64)
                assert result == expected, (n,scale,origin)
            counts['wheel_masks'] += m
            counts['nonunit_product_masks'] += m * (math.gcd(n,m) != 1)
    return counts


class PrimeOracle:
    """PARI isprime certifies every label independently of the solver."""

    def __init__(self, library):
        self.lib = ctypes.CDLL(str(library.resolve()))
        self.lib.pari_init.argtypes = [ctypes.c_size_t, ctypes.c_ulong]
        self.lib.strtoi.argtypes = [ctypes.c_char_p]
        self.lib.strtoi.restype = ctypes.c_void_p
        self.lib.isprime.argtypes = [ctypes.c_void_p]
        self.lib.isprime.restype = ctypes.c_long
        self.lib.pari_init(32_000_000, 100_000)

    def isprime(self, n):
        return self.lib.isprime(self.lib.strtoi(str(n).encode())) == 1

    def next_prime(self, lower):
        n = lower | 1
        while not self.isprime(n):
            n += 2
        return n


def true_offset(p, q):
    return p + q - math.isqrt(4*p*q - 1) - 1


def first_prime_at_or_beyond_offset(primes, p, z):
    # floor((sqrt(q)-sqrt(p))**2) first reaches z at this lower bound.
    root = math.isqrt(4*p*z)
    lower = p + z + root + (root*root < 4*p*z)
    return primes.next_prime(max(p + 1, lower))


def small_cases(primes):
    ps = [p for p in range(3, 74, 2) if primes.isprime(p)]
    for p, q in combinations(ps, 2):
        for bits in (0, 1, 3, 6):
            yield p, q, bits


def high_cases(primes):
    rng = random.Random(362755623)
    for width in (36, 40, 44, 48, 50, 51, 52):
        for bits in (0, 1, 3, 6, 13, 18, 24, 28):
            # Above sqrt(1/2)*2^width, with room for the two target gaps.
            p = primes.next_prime(rng.randrange(3 << (width-2), 7 << (width-3)))
            for z in ((1 << bits) - 1, 1 << bits):
                # At modest widths and large z a prime interval can skip one
                # offset. If so use a fresh origin from the same seeded arm.
                origin = p
                for _ in range(128):
                    q = first_prime_at_or_beyond_offset(primes, origin, z)
                    if true_offset(origin, q) == z:
                        break
                    origin = primes.next_prime(origin+2)
                else:
                    raise AssertionError(('could not construct endpoint', width, bits, z))
                yield origin, q, bits
    # Vary 12 to 48 low bits under an all-one high mask. Products near
    # the 104-bit ceiling exercise high Montgomery limbs and square roots.
    for low_bits in (12, 20, 28, 36, 44, 48):
        mask = (1 << 52) - (1 << low_bits)
        for bits in (0, 10, 24, 28):
            p = primes.next_prime(mask | rng.getrandbits(low_bits))
            q = primes.next_prime(mask | rng.getrandbits(low_bits))
            if p == q:
                q = primes.next_prime(q+2)
            assert (p*q).bit_length() == 104
            yield min(p,q), max(p,q), bits


def native_checks(dylib, cases, variants):
    lib = ctypes.CDLL(str(dylib.resolve()))
    factor = lib.split_factor
    word = ctypes.c_uint64
    u32 = ctypes.c_uint32
    factor.argtypes = [word, word, u32, u32, ctypes.POINTER(word)]
    factor.restype = ctypes.c_int32
    lib.split_prepare.argtypes = [u32]
    lib.split_prepare.restype = ctypes.c_size_t
    counts = Counter()
    for variant in variants:
        assert lib.split_prepare(variant) > 0, ('variant missing', variant)
        for n, bits in ((0,0),(1,2),(2,2),(10,4),(1009,8),
                        ((1<<104)+1,1),((1<<128)-1,0),(15,29),(15,(1<<32)-1)):
            out = word(123)
            assert factor(n >> 64, n & ((1<<64)-1), bits, variant, ctypes.byref(out)) == 0
            counts['invalid_or_prime'] += 1
        assert factor(0, 15, 3, variant, None) == 0
        assert factor(0, 15, 3, 255, ctypes.byref(word())) == 0
        for p,q,bits in cases:
            n = p*q
            assert 1 < p < q and n.bit_length() <= 104
            L = 1 << bits
            z = true_offset(p,q)
            expected = z < L
            if bits <= 6:
                # Independent integer discriminant scan also verifies short
                # windows directly, without assuming the unique sum formula.
                a = 1 + math.isqrt(4*n-1)
                found = []
                for s in range(a,a+L):
                    r = math.isqrt(s*s-4*n)
                    if r*r == s*s-4*n and (s-r)%2 == 0 and (s-r)//2 > 1:
                        found.append(s)
                assert found == ([p+q] if expected else [])
            out = word(0)
            answer = factor(n >> 64, n & ((1<<64)-1), bits, variant, ctypes.byref(out))
            assert answer == int(expected), (hex(n), z, L, variant, answer)
            if expected:
                assert out.value in (p,q) and n // out.value in (p,q)
            counts['split_calls'] += 1
            counts['hits'] += expected
            counts['excluded_at_right_edge'] += (z == L)
            counts['last_included_offset'] += (z == L-1)
            counts['sharing_wheel_prime'] += (math.gcd(n,1440*77) > 1)
            counts['104_bit'] += (n.bit_length() == 104)
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pari', required=True, type=Path, help='PARI shared library')
    parser.add_argument('--variants', type=int, nargs='+', default=[0,1,2,3,4])
    parser.add_argument('--library', type=Path, help='use a precompiled Rust cdylib')
    parser.add_argument('--source', type=Path, default=Path(__file__).with_name('split.rs'))
    args = parser.parse_args()
    primes = PrimeOracle(args.pari)
    try:
        cases = list(small_cases(primes)) + list(high_cases(primes))
    finally:
        primes.lib.pari_close()
    with tempfile.TemporaryDirectory() as temp:
        dylib = args.library
        if dylib is None:
            dylib = Path(temp) / ('split.dylib' if sys.platform == 'darwin' else 'split.so')
            source = args.source.read_bytes()
            snapshot = Path(temp) / 'split.rs'
            snapshot.write_bytes(source + WHEEL_BRIDGE)
            subprocess.run(['rustc','--edition=2021','--crate-type=cdylib','-O',
                            '-C','panic=abort','-C','target-cpu=generic',
                            '-C','no-vectorize-loops','-C','no-vectorize-slp',
                            str(snapshot),'-o',str(dylib)],check=True)
            print('source_sha256', hashlib.sha256(source).hexdigest())
            print(dict(check_absolute_wheel(dylib)))
        print('variants',args.variants,'cases',len(cases))
        print(dict(native_checks(dylib, cases, args.variants)))


if __name__ == '__main__':
    main()
