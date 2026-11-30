"""Check both short-circuit orders against direct calls to the pinned probes."""
import ctypes as ct
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import sys

from sequence_build import HERE, PREVIOUS, digest
sys.path.insert(0, str(PREVIOUS))
from rust_check import Mpz, Z, function

SEED = 429193
UINT = ct.c_uint
INT = ct.c_int


class Replay:
    def __init__(self, library):
        self.provider = ct.CDLL(str(library))
        self.probe = function(self.provider, "pp_hidden", [Z, Z, UINT], INT)
        self.replay = function(self.provider, "pp_sequence_replay",
                               [Z, Z, UINT, ct.POINTER(INT)], INT)
        self.init = function(self.provider, "pp_hidden_init_mode", [UINT], INT)

    def __call__(self, out, n, mode):
        status = (INT * 2)()
        code = self.replay(out, n, mode, status)
        return code, tuple(status)


def main():
    os.environ["PROBE_ROTATION_SEED"] = str(SEED)
    receipt = json.loads((HERE / "sequence_build.json").read_text())
    library = Path(receipt["command"][-1])
    assert digest(library) == receipt["sha256"][library.name]
    gmp = ct.CDLL("/opt/homebrew/opt/gmp/lib/libgmp.dylib")
    init = function(gmp, "__gmpz_init", [Z], None)
    clear = function(gmp, "__gmpz_clear", [Z], None)
    load = function(gmp, "__gmpz_set_str", [Z, ct.c_char_p, INT], INT)
    get = function(gmp, "__gmpz_get_str", [ct.c_void_p, INT, Z], ct.c_void_p)
    replay = Replay(library)
    assert replay.init(0) == replay.init(1) == 1
    assert replay.init(2) == -1
    direct = []
    for name, mode in [("image",2), ("brent",0)]:
        path = Path(receipt["providers"][name])
        assert digest(path) == receipt["sha256"][path.name]
        lib = ct.CDLL(str(path))
        assert function(lib, "pp_hidden_init_mode", [UINT], INT)(mode) == 1
        direct.append((function(lib, "pp_hidden", [Z, Z, UINT], INT), mode))
    b = (1 << 31) - 1
    numbers = list(range(1,80))
    numbers.extend([2**127-1,2**521-1,1048583*b**7,1048573*b**12,8191*b**11,65521*b**7,3*65521*b**9])
    rng = random.Random(124533)
    numbers.extend(rng.getrandbits(width) | (1 << (width-1)) for width in
                   (128,192,256) for _ in range(6))
    n, out = Mpz(), Mpz()
    init(n); init(out)
    patterns = Counter()
    distinct_hits = 0
    record = hashlib.sha256()
    try:
        for index, value in enumerate(numbers):
            encoded = format(value, "x").encode()
            assert load(n, encoded, 16) == 0
            buf = ct.create_string_buffer(len(encoded)+8)
            def read_value(mpz):
                get(buf, 16, mpz)
                return int(buf.value,16)
            control = []
            for fn, mode in direct:
                assert load(out,b"1",10) == 0
                ret = fn(out,n,mode)
                assert ret in (0,1)
                d = read_value(out)
                if ret == 1:
                    assert 1 < d < value and value%d == 0
                control.append((ret,d))
            distinct_hits += control[0][0] == control[1][0] == 1 and control[0][1] != control[1][1]
            for mode in (0,1):
                seq = control if mode == 0 else control[::-1]
                expected = seq[0] if seq[0][0] else seq[1]
                pat = (seq[0][0], -2 if seq[0][0] else seq[1][0])
                assert load(out,b"1",10)==0
                result, codes = replay(out,n,mode)
                assert (result,read_value(out)) == expected and codes == pat
                assert load(out,b"1",10)==0
                assert (replay.probe(out,n,mode),read_value(out)) == expected
                if index%11 == 0:
                    assert replay.probe(n,n,mode) == expected[0]
                    assert read_value(n) == (expected[1] if expected[0] else value)
                    assert load(n,encoded,16)==0
                patterns[f"{mode}/{','.join(map(str,pat))}"] += 1
                record.update(f"{value:x} {mode} {expected} {pat}\n".encode())
        for v in (b"0",b"-2"):
            assert load(n,v,10)==0
            for mode in (0,1):
                assert replay(out,n,mode) == (-1,(-2,-2))
                assert replay.probe(out,n,mode) == -1
        assert load(n,b"17",10)==0
        assert replay.probe(None,n,0)==replay.probe(out,None,1)==replay.probe(out,n,27)==-1
        assert replay.replay(out,n,0,None)==-1
    finally:
        clear(n);clear(out)
    assert patterns["0/0,1"] and patterns["0/0,0"] and patterns["1/0,0"]
    assert patterns["0/1,-2"] and patterns["1/1,-2"] and distinct_hits
    report = dict(seed=SEED, distinct_inputs=len(numbers), orders=2,
                  different_successful_divisors=distinct_hits, patterns=dict(sorted(patterns.items())),
                  decisions_sha256=record.hexdigest(), source_sha256=digest(Path(__file__)),
                  sequence_library_sha256=digest(library))
    (HERE/"sequence_check.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)


if __name__ == "__main__":
    main()
