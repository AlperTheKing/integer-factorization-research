"""Independent exact comparisons and unscreened stress tests for the order criterion."""
import argparse
from collections import Counter
import csv
import ctypes
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import random
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MASK = (1 << 64) - 1
LIMIT = 1 << 128
PSEUDOPRIMES = (2047, 1373653, 25326001, 3215031751, 2152302898747, 3474749660383,
                341550071728321, 3825123056546413051, 318665857834031151167461,
                3317044064679887385961981)


class Exact:
    def __init__(self, pari, flint):
        self.pari = ctypes.CDLL(str(pari))
        self.pari.pari_init.argtypes = [ctypes.c_size_t, ctypes.c_ulong]
        self.pari.pari_init.restype = None
        self.pari.pari_close.argtypes = []
        self.pari.pari_close.restype = None
        self.pari.strtoi.argtypes = [ctypes.c_char_p]
        self.pari.strtoi.restype = ctypes.c_void_p
        self.pari.isprime.argtypes = [ctypes.c_void_p]
        self.pari.isprime.restype = ctypes.c_long
        self.pari.pari_init(64000000, 200000)
        self.flint = ctypes.CDLL(str(flint))
        self.flint.flint_set_num_threads.argtypes = [ctypes.c_int]
        self.flint.flint_set_num_threads.restype = None
        self.flint.flint_set_num_threads(1)
        ptr = ctypes.POINTER(ctypes.c_long)
        for f in ('fmpz_init', 'fmpz_clear'):
            getattr(self.flint, f).argtypes = [ptr]
            getattr(self.flint, f).restype = None
        for name in ("fmpz_is_probabprime_BPSW", "fmpz_is_prime"):
            getattr(self.flint, name).argtypes = [ptr]
            getattr(self.flint, name).restype = ctypes.c_int
        self.flint.fmpz_set_str.argtypes = [ptr, ctypes.c_char_p, ctypes.c_int]
        self.flint.fmpz_set_str.restype = ctypes.c_int
        self.f = ctypes.c_long()
        self.flint.fmpz_init(ctypes.byref(self.f))

    def pari_prime(self, n):
        return self.pari.isprime(self.pari.strtoi(str(n).encode()))

    def flint_prime(self, n):
        ref = ctypes.byref(self.f)
        if self.flint.fmpz_set_str(ref, str(n).encode(), 10) != 0:
            raise ValueError(n)
        if n < 2 or (n > MASK and not self.flint.fmpz_is_probabprime_BPSW(ref)):
            return 0
        return self.flint.fmpz_is_prime(ref)

    def close(self):
        self.flint.fmpz_clear(ctypes.byref(self.f))
        self.pari.pari_close()


def make_corpus(oracle, panel):
    cases = {}

    def add(n, category, expected=None):
        if 0 <= n < LIMIT and n not in cases:
            cases[n] = (category, expected)

    def nearby_prime(anchor, direction):
        n = anchor | 1
        while not oracle.pari_prime(n):
            n += 2 * direction
        return n

    for n in range(4096):
        add(n, 'small', int(n >= 2 and all(n % p for p in range(2, 1 + math.isqrt(n)))))
    for n in PSEUDOPRIMES:
        add(n, 'strong-pseudoprime', 0)
    for center in [1 << b for b in (32, 63, 64, 78, 82, 96, 104, 108, 112, 127, 128)] + list(PSEUDOPRIMES[-2:]):
        for delta in range(-33, 34):
            add(center + delta, 'boundary')
        for direction in (-1,1):
            prime = nearby_prime(center + 2*direction, direction)
            add(prime, 'boundary-prime', 1)
    rng = random.Random(720013)
    for bits in (20, 31, 32, 40, 52, 63, 64, 65, 78, 81, 82, 83, 86, 94, 100, 108, 111, 112, 113, 127, 128):
        for _ in range(12):
            m = (1 << (bits-1)) | rng.getrandbits(bits - 1) | 1
            add(m, 'uniform-odd')
            p = nearby_prime(m, -1)
            add(p, 'random-prime', 1)
            for exponent in (2, 3, 4, 5):
                add(p ** exponent, 'prime-power', 0)
            # These products force a known divisor on both sides of the limb boundary.
            q = nearby_prime((1 << 31) | rng.getrandbits(31) | 1, -1)
            add(q*p, 'constructed-product', 0)
    for width in (19, 25, 30, 34):
        # Chernick Carmichael products, exact by the explicit factors and Korselt divisibility.
        k = 1 << width
        found = 0
        while found < 5:
            factors = [6*k + 1, 12*k + 1, 18*k + 1]
            if all(oracle.pari_prime(p) for p in factors):
                n = factors[0]*factors[1]*factors[2]
                assert all((n-1) % (p-1) == 0 for p in factors)
                add(n, 'carmichael', 0)
                found += 1
            k += 1
    # Smooth-neighbour and residual prime-square cases exercise the order factorization.
    for exponent in (32, 45, 58, 72, 88, 104):
        for sign in (-1, 1):
            for odd in (3, 15, 37, 105, 313, 1009, 3001):
                add((odd << exponent) + sign, 'smooth-neighbour')
    for bits in (20, 28, 32, 39, 46, 51, 54):
        r = nearby_prime((1 << (bits-1)) + 170031, 1)
        for k in (2, 4, 6, 10, 30):
            for sign in (-1,1):
                add(k*r*r + sign, 'prime-square-neighbour')
    with panel.open() as f:
        for row in csv.DictReader(f, delimiter='\t'):
            for key, result in [('p_hex', 1), ('q_hex', 1), ('n_hex', 0)]:
                add(int(row[key], 16), 'confirmation-factor' if result else 'confirmation-product', result)
    return cases


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('candidate', 'stock', 'pari', 'flint', 'panel', 'out'):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    proof = ctypes.CDLL(str(args.candidate))
    stock = ctypes.CDLL(str(args.stock))
    signature = [ctypes.c_uint64, ctypes.c_uint64]
    proof.pairproof_prime.argtypes = stock.stockproof_prime.argtypes = signature
    proof.pairproof_prime.restype = stock.stockproof_prime.restype = ctypes.c_int
    stock.stockproof_audit.argtypes = signature+[ctypes.c_int,ctypes.POINTER(ctypes.c_int)]
    stock.stockproof_audit.restype = ctypes.c_int
    oracle = Exact(args.pari, args.flint)
    rows = []
    try:
        corpus = make_corpus(oracle, args.panel)
        for n, (category, expected) in sorted(corpus.items()):
            truth = oracle.pari_prime(n)
            cert, h, l = ctypes.c_int(), n>>64, n & MASK
            decisions = [oracle.flint_prime(n), proof.pairproof_prime(h,l),stock.stockproof_prime(h,l),
                         stock.stockproof_audit(h,l,0,ctypes.byref(cert))]
            if truth not in (0,1) or any(x != truth for x in decisions) or expected not in (None,truth):
                raise ValueError((n,category,truth,decisions,expected))
            rows.append((format(n,'x'),category,truth,cert.value))
        forced = 0
        for n in (0, 1, 2, 3, 4, 561, 2**64-59, 2**64+1, 2**89-1, *PSEUDOPRIMES[-2:], 2**127-1, LIMIT-1):
            route = ctypes.c_int()
            d = stock.stockproof_audit(n>>64,n & MASK,1,ctypes.byref(route))
            if d != oracle.pari_prime(n) or route.value != 2:
                raise ValueError(('inconclusive fallback', n))
            forced += 1
    finally:
        oracle.close()
    data = io.StringIO()
    writer = csv.writer(data, delimiter='\t', lineterminator='\n')
    writer.writerow(('n_hex','category','prime','stock_route'))
    writer.writerows(rows)
    output = args.out / 'check-corpus.tsv.gz'
    output.write_bytes(gzip.compress(data.getvalue().encode(),mtime=0))
    # Link the original scalar bridge against the exact same Rust source and add
    # private-function checks in the test binary. The distributed dylib is untouched.
    meta = json.loads((args.candidate.parent/'proof_build.json').read_text())
    source = HERE/'proof.rs'
    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    if meta['hashes'][source.name] != sha(source) or meta['hashes'][args.candidate.name] != sha(args.candidate):
        raise ValueError("audit source or dylib differs from build manifest")
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        fixture = tmp/'check.rs'
        fixture.write_text(source.read_text() + '\n' + (HERE/'check_split.rs').read_text())
        flags = ['-C','target-cpu=generic','-C','opt-level=2','-C','overflow-checks=yes']
        command = ['rustc', '--edition=2021', *flags, fixture, '-C',
                   'link-arg='+str(args.candidate.parent/'proof_bridge.o'),
                   '-L', 'native='+str(args.flint.parent), '-l', 'flint', '-C',
                   'link-arg=-Wl,-rpath,'+str(args.flint.parent), '-o', tmp/'check']
        subprocess.run(command, check=True)
        direct = subprocess.check_output([tmp/'check'],text=True).strip()
    totals = {'inputs':len(rows),'prime':sum(r[2] for r in rows),'forced_inconclusive':forced,
              'categories':dict(Counter(r[1] for r in rows)), 'stock_routes':dict(Counter(r[3] for r in rows)),
              'direct_sides':direct, 'hashes':{p.name:sha(p) for p in (args.candidate,args.stock,args.pari,args.flint,args.panel,output,Path(__file__),HERE/'check_split.rs')}}
    (args.out/'check-result.json').write_text(json.dumps(totals,indent=2)+'\n')
    print(json.dumps(totals,indent=2))


if __name__ == '__main__':
    main()
