"""Certify the table and exercise the full composition on independent edge cases."""
from collections import Counter
import ctypes as C
import json
import os
from pathlib import Path

from broad_image_check import BOUND, check_tables, factors
from sequence_check import HERE, INT, Mpz, SEED, UINT, Z, digest, function


def main():
    os.environ["PROBE_ROTATION_SEED"] = str(SEED)
    stored = json.loads((HERE/"complete_build.json").read_text())
    paths = {key: Path(path) for key, path in stored["providers"].items()}
    api = Path(stored["commands"][-1][-1])
    for path in (*paths.values(), api):
        assert digest(path) == stored["sha256"][path.name]
    assert all(key not in os.environ for key in ("SEQUENCE_BROAD_LIB","SEQUENCE_TAIL_LIB","SEQUENCE_BRENT_LIB"))
    table_counts = check_tables(api.parent/"prime_tail_tables.rs", stored)
    full = json.loads((HERE/"broad_image_build.json").read_text())["schedules"][1]
    tail = stored["schedules"][0]
    degrees = set(full["degrees"] + tail["degrees"])
    assert all(any(k % d == 0 for d in degrees) for k in range(2, 129))
    assert all(p in degrees for p in range(2,129) if factors(p) == [(p,p)])
    assert full["visits"] + tail["visits"] == stored["total_visits"] == 798872
    lib = C.CDLL(str(api))
    setup = function(lib,"pp_hidden_init_mode",[UINT],INT)
    timed = function(lib,"pp_hidden",[Z,Z,UINT],INT)
    replay = function(lib,"pp_complete_replay",[Z,Z,UINT,C.POINTER(INT)],INT)
    assert setup(0) == setup(1) == 1 and setup(2) == -1
    classical = C.CDLL(str(paths["brent"]))
    assert function(classical,"pp_hidden_init_mode",[UINT],INT)(0) == 1
    brent = function(classical,"pp_hidden",[Z,Z,UINT],INT)
    gmp = C.CDLL("/opt/homebrew/opt/gmp/lib/libgmp."+api.suffix[1:])
    init = function(gmp,"__gmpz_init",[Z],None)
    clear = function(gmp,"__gmpz_clear",[Z],None)
    put = function(gmp,"__gmpz_set_str",[Z,C.c_char_p,INT],INT)
    get = function(gmp,"__gmpz_get_str",[C.c_void_p,INT,Z],C.c_void_p)
    n,out = Mpz(),Mpz()
    init(n); init(out)
    patterns = Counter()
    edge = next(x for x in range(BOUND,1,-2) if factors(x) == [(x,x)])
    above = next(x for x in range(BOUND+2,2*BOUND,2) if factors(x) == [(x,x)])
    base = 2**31-1
    assert factors(base) == [(base,base)]
    def assign(z,v):
        assert put(z,format(v,"x").encode(),16) == 0

    def case(value, expected=None, stage=None, alias=False):
        buf = C.create_string_buffer(len(format(value,"x"))+32)
        def read(z):
            get(buf,16,z)
            return int(buf.value,16)
        for mode in (0,1):
            assign(n,value); assign(out,1)
            flags = (INT*3)()
            code = replay(out,n,mode,flags)
            divisor = read(out) if code == 1 else 0
            assert code in (0,1)
            if code:
                assert 1 < divisor < value and value % divisor == 0
            else:
                assert read(out) == 1
            assert mode or flags[2] == -2
            if flags[0] == 1:
                assert list(flags) == [1,-2,-2]
            elif flags[1] == 1:
                assert list(flags) == [0,1,-2]
            else:
                assert list(flags)[:2] == [0,0]
                if mode:
                    assign(out,1)
                    direct = brent(out,n,0)
                    assert direct == code == flags[2]
                    assert read(out) == (divisor or 1)
            if stage is not None:
                assert tuple(flags[:2]) == stage
            if expected is not None and (expected or mode == 0):
                assert divisor == expected
            assign(n,value); assign(out,1)
            dest = n if alias else out
            assert timed(dest,n,mode) == code
            assert read(dest) == (divisor or (value if alias else 1))
            patterns[f"{mode}/" + ",".join(map(str,flags))] += 1

    try:
        for k in (*range(2,129), 129,130,254,262,381):
            in_prefix = any(k % e == 0 for e in full["degrees"])
            case(edge*base**k,edge,(1,-2) if in_prefix else (0,1),alias=k % 11 == 0)
        for k in (1,131,137):
            case(edge*base**k,0,(0,0),alias=True)
        for k in (2,17):
            case(above*base**k,0,(0,0))
        for value in (1,2,3,base,2**127-1,base**3):
            case(value,0,(0,0),alias=True)
        for k in (3,4,23,127):
            case(3*base**k,3)
            case(edge*(2*base)**k,2)
        a,b = 10007,10009
        assert all(factors(x) == [(x,x)] for x in (a,b)) and a*b < BOUND
        case(a*b,0,(0,0),alias=True)
        for k in (2,3,23,127):
            case((a*b)*base**k, a*b)
        for value in (0,-1):
            assign(n,value)
            assert timed(out,n,0) == -1
        assign(n,31)
        assert timed(None,n,0) == timed(out,None,1) == timed(out,n,2) == replay(out,n,0,None) == -1
    finally:
        clear(n); clear(out)
    assert patterns["1/0,0,1"] and patterns["1/0,0,0"]
    record = dict(table=table_counts, patterns=dict(sorted(patterns.items())), decisions=sum(patterns.values()),
                  last_bounded_prime=edge, first_prime_above_bound=above,
                  sha256={p.name:digest(p) for p in (*paths.values(),api,Path(__file__))})
    (HERE/"complete_check.json").write_text(json.dumps(record,indent=2)+"\n")
    print(record)


if __name__ == "__main__":
    main()
