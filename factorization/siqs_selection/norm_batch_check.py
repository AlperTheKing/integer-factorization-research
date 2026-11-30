"""Build the bounded GMP screen and compare every verdict with direct division. No clocks."""
import ctypes as C
import hashlib
import json
import os
import platform
import subprocess
import sys
from itertools import groupby
from math import gcd, prod
from pathlib import Path

from norm_online import ARCH, HERE, archived_streams, candidate_points, configured_base, is_prime

SOURCE = HERE / "norm_batch.rs"
OUT = Path(os.environ.get("NORM_BATCH_OUT", "/private/tmp/siqs-norm-batch"))
MAX = 2**64-1
P32, P64, P8 = (C.POINTER(t) for t in (C.c_uint32, C.c_uint64, C.c_uint8))


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / ("libnorm.dylib" if sys.platform == "darwin" else "libnorm.so")
    cmd = ["rustc", "--edition=2021", "--crate-type=cdylib", "-C", "opt-level=3",
           "-C", "target-cpu=generic", "-C", "no-vectorize-loops", "-C", "no-vectorize-slp"]
    if sys.platform == "darwin":
        cmd.extend(["-L", os.environ.get("GMP_LIB", "/opt/homebrew/opt/gmp/lib")])
    cmd.extend([str(SOURCE), "-o", str(target)])
    subprocess.run(cmd, check=True)
    lib = C.CDLL(str(target))
    lib.norm_screen_new.argtypes, lib.norm_screen_new.restype = [P32, C.c_size_t], C.c_void_p
    lib.norm_screen_test.argtypes, lib.norm_screen_test.restype = [C.c_void_p, P64, P8, C.c_size_t], C.c_int
    lib.norm_screen_free.argtypes, lib.norm_screen_free.restype = [C.c_void_p], None
    return lib, target, cmd


def prepare(lib, base):
    return lib.norm_screen_new((C.c_uint32 * len(base))(*base), len(base))


def trial(q, base):
    if q == 0:
        return False
    for p in base:
        while q % p == 0:
            q //= p
        if q == 1:
            return True
    return q == 1


def classify(lib, handle, values, base):
    assert all(0 <= q <= MAX for q in values)
    inputs = (C.c_uint64 * len(values))(*values)
    outputs = (C.c_uint8 * len(values))()
    status = lib.norm_screen_test(handle, inputs, outputs, len(values))
    assert status == 0 and list(outputs) == [trial(q, base) for q in values]
    return sum(outputs)


def exact_base_product(base):
    def power(p):
        x = p
        while x <= MAX//p:
            x *= p
        return x
    return prod(power(p) for p in base)


def boundary(lib):
    seen = 0
    for invalid in ([0], [1], [2, 2], [3, 2], [2, 4], [4294967295]):
        assert not prepare(lib, invalid)
    assert lib.norm_screen_test(None, None, None, 0) == -1
    for base in ([], [2], [2, 3, 5], [2, 4294967291]):
        handle = prepare(lib, base)
        assert handle and lib.norm_screen_test(handle, None, None, 0) == 0
        assert lib.norm_screen_test(handle, None, None, 1) == -1
        inputs = [0, 1, 2, 4, 8, 9, 15, 30, 1 << 63, 3**40, 5**27, MAX,
                  4294967291**2, 2*4294967291, 4294967291, 7*11*13]
        for length in (0, 1, 2, 3, 5, 15, 31, 32, 33, 63, 64, 65, 127, 201):
            values = [inputs[(i+i//len(inputs)) % len(inputs)] for i in range(length)]
            classify(lib, handle, values, base)
            seen += length
        lib.norm_screen_free(handle)
    lib.norm_screen_free(None)
    return seen


def stream_check(lib, n, k, rows):
    base = configured_base(n, k)
    d = n*k
    previous, eligible = set(), 0
    total = smooth = batches = blocks = max_bits = 0
    digest = hashlib.sha256()
    handle = prepare(lib, base)
    assert handle
    try:
        for position, batch in groupby(rows, lambda row: int(row["positions"])):
            values = []
            for row in batch:
                r = int(row["residual"])
                if r == 1 or r in previous:
                    continue
                previous.add(r)
                if not is_prime(r) or gcd(r, 2*d) != 1:
                    continue
                eligible += 1
                u = int(row["raw_u"])
                for x, y, q in candidate_points(d, u, r, 4):
                    magnitude = abs(q)
                    digest.update(f"{position}\t{r}\t{x}\t{y}\t{q}\n".encode())
                    values.append(magnitude)
                    max_bits = max(max_bits, magnitude.bit_length())
            if values:
                batches += 1
                blocks += (len(values)+63)//64
                total += len(values)
                smooth += classify(lib, handle, values, base)
    finally:
        lib.norm_screen_free(handle)
    return dict(n_hex=f"{n:x}", k=k, primes=len(base), product_bits=exact_base_product(base).bit_length(),
                nonempty_arrival_batches=batches, tree_blocks=blocks, eligible_anchor_count=eligible,
                tested=total, max_quotient_bits=max_bits, smooth=smooth, candidate_sha256=digest.hexdigest())


def main():
    lib, binary, cmd = build()
    boundary_queries = boundary(lib)
    receipt = []
    for (n,k), rows in archived_streams():
        if k > 0:
            receipt.append(stream_check(lib, n, k, rows))
    assert len(receipt) == 8
    total, hits = (sum(r[field] for r in receipt) for field in ("tested", "smooth"))
    assert (total, hits) == (58170, 149)
    output = dict(archive_sha256=hashlib.sha256(ARCH.read_bytes()).hexdigest(),
                  rust_source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                  binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(), binary=str(binary),
                  build=cmd, rustc=subprocess.check_output(["rustc", "--version"], text=True).strip(),
                  machine=platform.machine(), system=platform.system(), boundary_queries=boundary_queries,
                  streams=receipt, total=total, smooth=hits)
    (HERE / "norm_batch_check.json").write_text(json.dumps(output, indent=2)+"\n")
    print(f"{total} archive verdicts, {hits} hits, {boundary_queries} boundary verdicts")


if __name__ == "__main__":
    main()
