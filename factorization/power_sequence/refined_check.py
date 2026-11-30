"""Check substitution, preservation on miss, tracer, verified power and in-place calls."""
import argparse
from collections import Counter
import ctypes as ct
import json
import os
from pathlib import Path

from sequence_check import Mpz, Z, function, HERE, digest, UINT, INT

GMP = "/opt/homebrew/opt/gmp/lib/libgmp.dylib"
SEED = 429193


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", action="store_true")
    stock = parser.parse_args().stock
    name = "refined_stock" if stock else "refined"
    report = json.loads((HERE/(name+"_build.json")).read_text())
    library = Path(report["command"][-1])
    os.environ["PROBE_ROTATION_SEED"] = str(SEED)
    providers = {k:Path(v) for k,v in report["providers"].items()}
    for path in (library, *providers.values()):
        assert digest(path)==report["sha256"][path.name]

    harness = ct.CDLL(str(library))
    gmp = ct.CDLL(GMP)
    init = function(gmp,"__gmpz_init",[Z],None)
    clear = function(gmp,"__gmpz_clear",[Z],None)
    load = function(gmp,"__gmpz_set_str",[Z,ct.c_char_p,INT],INT)
    get = function(gmp,"__gmpz_get_str",[ct.c_void_p,INT,Z],ct.c_void_p)
    perfect = function(gmp,"__gmpz_perfect_power_p",[Z],INT)
    find = function(harness,"pp_hidden",[Z,Z,UINT],INT)
    trace = function(harness,"pp_refined_replay",[Z,Z,UINT,ct.POINTER(INT),Z],INT)
    prepare = function(harness,"pp_hidden_init_mode",[UINT],INT)
    assert prepare(1)==prepare(0)==1 and prepare(9)==-1
    direct = {}
    for k,m in (("brent",0),("image",2)):
        probe = ct.CDLL(str(providers[k]))
        assert function(probe,"pp_hidden_init_mode",[UINT],INT)(m)==1
        direct[k]=function(probe,"pp_hidden",[Z,Z,UINT],INT)
    refinement = ct.CDLL(str(providers["refine"]))
    assert function(refinement,"pp_refine_init",[],INT)()==1
    direct_refine = function(refinement,"pp_refine",[Z,Z,Z],INT)
    s, p, q = (1<<26)-5, 65537, (1<<31)-1
    inputs = list(range(1,45)) + [13*17**2, s*(p*q)**60, (p*q)**9, 8191*q**13,
              0x100007*q**5, (1<<127)-1, (1<<521)-1, 65521*(8191*q)**14,
              s*(3*p)**12, s*(2*q)**12, s*(2*p)**18, s*(17*q)**54]
    x,y,d,c = Mpz(),Mpz(),Mpz(),Mpz()
    for z in (x,y,d,c): init(z)
    patterns=Counter()
    steps=[]
    try:
        for value in inputs:
            buf=ct.create_string_buffer(len(format(value,"x"))+8)
            def as_int(z):
                get(buf,16,z)
                return int(buf.value,16)
            def set_int(z,v):
                assert load(z,format(v,"x").encode(),16)==0
            for mode in (0,1):
                set_int(x,value);set_int(y,1)
                status=[-2,-2,-2]; divisor=0; original=0
                if mode==0:
                    status[0]=direct["image"](y,x,2)
                    if status[0]: divisor=as_int(y)
                if not divisor:
                    status[1]=direct["brent"](y,x,0)
                    if status[1]:
                        original=as_int(y); divisor=original
                        status[2]=direct_refine(c,x,y)
                        if status[2]==1:
                            divisor=as_int(c)
                            assert divisor!=original and 1<divisor<value and value%divisor==0
                            set_int(c,value//divisor)
                            assert perfect(c)
                expected=int(bool(divisor))
                assert not original or value%original==0
                set_int(y,1);set_int(d,1)
                trace_result=(INT * 3)()
                assert trace(y,x,mode,trace_result,d)==expected
                assert list(trace_result)==status and as_int(d)==original
                assert as_int(y)==(divisor or 1)
                set_int(y,1)
                assert find(y,x,mode)==expected and as_int(y)==(divisor or 1)
                assert find(x,x,mode)==expected and as_int(x)==(divisor or value)
                patterns[f"{mode}/"+",".join(map(str,status))]+=1
                if status[2]==1 and original not in (2,3):
                    steps.append(dict(bits=value.bit_length(),mode=mode,d=hex(original),c=hex(divisor)))
        for v in (b"0",b"-5"):
            assert load(x,v,10)==0
            for mode in (0,1):
                assert find(y,x,mode)==-1
        assert load(x,b"23",10)==0
        assert find(None,x,0)==find(y,None,1)==find(y,x,9)==-1
        status=(INT*3)()
        assert trace(y,x,0,status,y)==trace(y,x,0,status,x)==trace(y,x,0,None,d)==-1
        # Supply a directly known Brent-like divisor to check the mathematical fixture.
        value=s*(p*q)**60
        set_int(x,value);set_int(d,p);set_int(c,0)
        fixture=direct_refine(c,x,d)
        if not stock:
            assert fixture==1 and as_int(c)==s and value//s==(p*q)**60
    finally:
        for z in (x,y,d,c):clear(z)
    assert any(k.endswith(",1") for k in patterns)
    assert any(k.endswith(",0") for k in patterns)
    data=dict(seed=SEED,inputs=len(inputs),orders=2,patterns=dict(sorted(patterns.items())),
              sample_substitutions=steps,known_m60_fixture=dict(d=p,c=s,returned=fixture),
              sha256={p.name:digest(p) for p in (Path(__file__),library,*providers.values())})
    (HERE/(name+"_check.json")).write_text(json.dumps(data,indent=2)+"\n")
    print(name, len(inputs),dict(patterns),steps[:2])


if __name__=="__main__":main()
