"""Check divisor validity, deterministic cache reuse, and ABI boundaries."""
import ctypes as ct
import sys


def check(path):
    lib = ct.CDLL(path)
    word = ct.c_uint64
    word_ptr = ct.POINTER(word)
    lib.facul_open.argtypes = [word, word]
    lib.facul_open.restype = ct.c_void_p
    lib.facul_close.argtypes = [ct.c_void_p]
    lib.facul_close.restype = None
    lib.facul_apply.argtypes = [ct.c_void_p, ct.c_char_p, word_ptr, word_ptr]
    lib.facul_stage.argtypes = [ct.c_char_p, word, word, word_ptr, word_ptr]

    stages = b'p1 pplus27 pplus65 ecm12a ecm12b ecm16 ecmsigma default'.split()
    mask = (1 << 64) - 1
    assert lib.facul_prepare() == 0
    assert not lib.facul_open(127, mask)
    assert not lib.facul_open(128, 2)
    checked = 0
    hits = set()
    composites = [((1 << 31) - 1) * ((1 << 61) - 1),
                  ((1 << 19) - 1) * ((1 << 89) - 1)]
    for bits in (72, 96, 97, 126, 127, 128):
        q = (((1 << (bits - 1)) // 1009) + 3) | 1
        n = 1009 * q
        assert n.bit_length() == bits
        composites.append(n)
    for n in composites:
        hi, lo = n >> 64, n & mask
        ctx = lib.facul_open(hi, lo)
        assert ctx
        try:
            for stage in stages:
                fhi, flo = word(), word()
                status = lib.facul_apply(ctx, stage, ct.byref(fhi), ct.byref(flo))
                factor = (fhi.value << 64) | flo.value
                if status == 1:
                    assert 1 < factor < n and n % factor == 0
                    hits.add(stage)
                else:
                    assert status == 0 and factor == 0
                assert lib.facul_stage(stage, hi, lo, ct.byref(fhi), ct.byref(flo)) == status
                assert (fhi.value << 64) | flo.value == factor
                checked += 2
            assert lib.facul_apply(ctx, b'unknown', ct.byref(fhi), ct.byref(flo)) == -1
        finally:
            lib.facul_close(ctx)
    assert hits == set(stages)
    print(f'{checked} stage calls passed. Every method produced a verified divisor.')


if __name__ == '__main__':
    check(sys.argv[1])
