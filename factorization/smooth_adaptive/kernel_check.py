"""Exercise scalar and intra-input parallel C entry points against exact Python arithmetic."""
import ctypes as c
import hashlib
import json
import random
from pathlib import Path

from ref_check import DEFAULT as REFS, HERE, P, U, Z, PRIMES, decompose, fixtures, load, read_z, set_z

LIB = Path("/private/tmp/smooth-adaptive/libsa_kernel.dylib")


def bind():
    g, _ = load(REFS)
    library = c.CDLL(str(LIB))
    for name, args, ret in [
        ("sa_new", [U], P), ("sa_free", [P], None),
        ("sa_extract", [P, P, c.POINTER(U), P, U], c.c_int),
        ("sa_serial_stats", [P, c.POINTER(c.c_uint64)], None),
    ]:
        f = getattr(library, name)
        f.argtypes, f.restype = args, ret
    return g, library


def generated():
    rng = random.Random(202611908)
    values = set(range(1, 4097))
    extra = []
    for width in [63, 64, 65, 99, 101, 103, 126, 127, 128, 129, 193, 255]:
        r = max(1, (1 << width) - 1)
        while any(r % p == 0 for p in PRIMES):
            r -= 2
        for mult in [1, 3**20, 7**19*59**17*199**23, 997**3, (3*13*59*997)**99]:
            values.add(r*mult)
    for width in [256,1024,2048,4096,8192]:
        for alphabet in [rng.sample(PRIMES,8),PRIMES]:
            for _ in range(4):
                n = 1
                while n.bit_length() < width:
                    n *= rng.choice(alphabet)
                extra.append(n)
    values.update(extra)
    return [(n,*decompose(n)) for n in sorted(values)] + fixtures()


def run():
    g, lib = bind()
    output = (U*168)()
    source, residual = Z(), Z()
    gz_init = getattr(g, "__gmpz_init")
    gz_clear = getattr(g, "__gmpz_clear")
    gz_init(c.byref(source))
    gz_init(c.byref(residual))
    cases = generated()
    rows = []
    assert not lib.sa_new(5)
    for method in range(5):
        for cap in [1,2]:
            ctx = lib.sa_new(method)
            assert ctx
            for k, (n, expected, remain) in enumerate(cases):
                set_z(g,source,n)
                # Periodically place residual directly over input, including on the two-worker path.
                alias = k % 23 == 0
                out = c.byref(source if alias else residual)
                assert lib.sa_extract(ctx,c.byref(source),output,out,cap)==1,(method,cap,k)
                assert list(output)==expected and read_z(g,out)==remain,(method,cap,k,n.bit_length())
                if not alias:
                    assert read_z(g,c.byref(source))==n
            stats=(c.c_uint64*5)()
            lib.sa_serial_stats(ctx,stats)
            if cap==1 and method==4:
                assert min(stats[:3])>0,list(stats)
            if cap==1 and method==2:
                assert min(stats[3:])>0,list(stats)
            for x in [0,-153]:
                set_z(g,source,x)
                assert not lib.sa_extract(ctx,c.byref(source),output,c.byref(residual),cap)
            set_z(g,source,77)
            assert not lib.sa_extract(ctx,c.byref(source),output,c.byref(residual),3)
            rows.append(dict(method=method,workers=cap,inputs=len(cases),serial_stats=list(stats) if cap==1 else None))
            lib.sa_free(ctx)
    gz_clear(c.byref(residual))
    gz_clear(c.byref(source))
    result=dict(checks=sum(x["inputs"] for x in rows),per_arm=rows,
                kernel=hashlib.sha256(LIB.read_bytes()).hexdigest(),references=hashlib.sha256(REFS.read_bytes()).hexdigest(),
                cases=[str(len(cases)), "positive; mixed tails, exact exponent boundaries, aliases and word transitions"],
                rejected=["zero","negative","unsupported worker cap","unsupported method"])
    (HERE/"kernel_check.json").write_text(json.dumps(result,indent=2)+"\n")
    print("Verified",result["checks"],"exponent vectors and exact residuals")

if __name__=="__main__":
    run()
