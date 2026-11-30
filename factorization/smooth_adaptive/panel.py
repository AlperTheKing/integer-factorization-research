"""Independent exact-width complete-factorization inputs and arithmetic labels."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reference104" / "cofactor_strategy"))
from study_setup import Cert, PARI

PRIMES = [x for x in range(2, 998) if all(x % j for j in range(2, math.isqrt(x) + 1))]
WIDTHS = (256, 1024, 2048, 4096, 8192)
CLASSES = ("broad", "sparse", "prime-tail", "composite-tail")
SEEDS = {"discovery": (1846133, 1846207), "confirmation": (1852291, 1852337)}


def proven_prime(bits, rng, cert, used):
    while True:
        x = rng.getrandbits(bits) | (1 << (bits-1)) | 1
        if x not in used and all(x % p for p in PRIMES) and cert.prime(x):
            used.add(x)
            return x


def generate():
    cert = Cert(PARI)
    seen_n, tail_primes = set(), set()
    try:
        assert len(PRIMES) == 168 and all(cert.prime(p) for p in PRIMES)
        for name, seeds in SEEDS.items():
            records = []
            for seed in seeds:
                for bits in WIDTHS:
                    for family in CLASSES:
                        for i in range(5):
                            rng = random.Random(f"adaptive-997-v1/{seed}/{bits}/{family}/{i}")
                            if family == "sparse":
                                pool = rng.sample(PRIMES, 8)
                            elif family == "composite-tail":
                                pool = rng.sample(PRIMES, 24)
                            else:
                                pool = PRIMES
                            tail = []
                            if family == "prime-tail":
                                tail = [proven_prime((43, 101, 193, 101, 43)[i], rng, cert, tail_primes)]
                            elif family == "composite-tail":
                                tail = [proven_prime(k,rng,cert,tail_primes) for k in (17,43)]
                            while True:
                                exps = {}
                                n = math.prod(tail)
                                while n.bit_length() < bits:
                                    p = rng.choice(pool[:2] if family == "composite-tail" and rng.randrange(4) < 3 else pool)
                                    n *= p
                                    exps[p] = exps.get(p, 0) + 1
                                if n.bit_length() == bits and n not in seen_n:
                                    break
                            seen_n.add(n)
                            exps.update({p:1 for p in tail})
                            assert math.prod(p**e for p,e in exps.items()) == n
                            records.append(dict(id=f"{seed}-{bits}-{family}-{i}", seed=seed, bits=bits,
                                family=family, role="warm" if i == 4 else "formal",
                                n_hex=f"{n:x}", factors=",".join(f"{p:x}^{e}" for p,e in sorted(exps.items()))))
            buf = io.StringIO()
            writer = csv.DictWriter(buf, fieldnames=records[0], delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
            path = HERE / f"{name}_inputs.tsv.gz"
            blob = gzip.compress(buf.getvalue().encode(), mtime=0)
            if path.exists() and path.read_bytes() != blob:
                raise ValueError(f"frozen input file differs: {path}")
            path.write_bytes(blob)
            print(name, len(records), hashlib.sha256(blob).hexdigest())
    finally:
        cert.close()


if __name__ == "__main__":
    generate()
