"""Verify traced and measured three-stage orders against all original native decisions."""
from collections import Counter
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path

from sequence_check import Mpz, Z, function, HERE, digest, UINT, INT, SEED


def main():
    os.environ["PROBE_ROTATION_SEED"]=str(SEED)
    manifest=json.loads((HERE/"broad_sequence_build.json").read_text())
    provider={k:Path(v) for k,v in manifest["providers"].items()}
    sequence=Path(manifest["command"][-1])
    for path in (sequence,*provider.values()):
        assert digest(path)==manifest["sha256"][path.name]
    child={}
    for key in ("image","broad","brent"):
        lib=ct.CDLL(str(provider[key]))
        init=function(lib,"pp_hidden_init_mode",[UINT],INT)
        for mode in {"image":(2,),"broad":(0,1),"brent":(0,)}[key]:assert init(mode)==1
        child[key]=function(lib,"pp_hidden",[Z,Z,UINT],INT)
    ordered=ct.CDLL(str(sequence))
    prepare=function(ordered,"pp_hidden_init_mode",[UINT],INT)
    timed=function(ordered,"pp_hidden",[Z,Z,UINT],INT)
    replay=function(ordered,"pp_broad_replay",[Z,Z,UINT,ct.POINTER(INT)],INT)
    assert all(prepare(i)==1 for i in range(3)) and prepare(3)==-1
    gmp=ct.CDLL("/opt/homebrew/opt/gmp/lib/libgmp.dylib")
    init=function(gmp,"__gmpz_init",[Z],None);clear=function(gmp,"__gmpz_clear",[Z],None)
    load=function(gmp,"__gmpz_set_str",[Z,ct.c_char_p,INT],INT)
    get=function(gmp,"__gmpz_get_str",[ct.c_void_p,INT,Z],ct.c_void_p)
    vals=list(range(1,48))+[2**127-1,2**521-1,(1<<191)+252835,1048583*(2**31-1)**7]
    vals += [s*((2**23-1)*(2**29-3))**k for k in (5,11,24,52,60) for s in
             (8191,65521,524287,2097143,67108859)]
    n,d=Mpz(),Mpz();init(n);init(d)
    counts=Counter(); different=0; checksum=hashlib.sha256()
    try:
        for i,value in enumerate(vals):
            encoded=format(value,"x").encode()
            assert load(n,encoded,16)==0
            buf=ct.create_string_buffer(len(encoded)+8)
            def read_value(z):
                get(buf,16,z)
                return int(buf.value,16)
            controls={}
            for key,submode in (("image",2),("broad",0),("broad",1),("brent",0)):
                assert load(d,b"1",10)==0
                code=child[key](d,n,submode)
                assert code in (0,1)
                v=read_value(d)
                if code==1: assert 1<v<value and value%v==0
                controls[key,submode]=(code,v)
            if len({d for hit,d in controls.values() if hit})>1:different+=1
            for mode in range(3):
                order=([("image",2)] if mode==2 else [])+[("broad",int(mode!=0)),("brent",0)]
                stages=[-2]*3; expected=0
                for key,submode in order:
                    code,v=controls[key,submode]
                    stages[("image","broad","brent").index(key)]=code
                    if code:
                        expected=v
                        break
                assert load(d,b"1",10)==0
                actual=(INT*3)()
                assert replay(d,n,mode,actual)==int(bool(expected)) and list(actual)==stages
                assert read_value(d)==(expected or 1)
                assert load(d,b"1",10)==0
                assert timed(d,n,mode)==int(bool(expected)) and read_value(d)==(expected or 1)
                if i%7==0:
                    assert timed(n,n,mode)==int(bool(expected)) and read_value(n)==(expected or value)
                    assert load(n,encoded,16)==0
                counts[f"{mode}/"+",".join(map(str,stages))]+=1
                checksum.update(f"{value:x}|{mode}|{stages}|{expected:x}\n".encode())
        for bad in (b"0",b"-1"):
            assert load(n,bad,10)==0
            for mode in range(3): assert timed(d,n,mode)==-1
        assert load(n,b"31",10)==0
        assert timed(None,n,0)==timed(d,None,1)==timed(d,n,3)==replay(d,n,0,None)==-1
    finally:
        clear(n);clear(d)
    assert different>0 and any(k.endswith(",0,1") for k in counts)
    assert counts["2/1,-2,-2"] and counts["2/0,0,0"]
    results=dict(seed=SEED,inputs=len(vals),modes=3,multiple_different_hits=different,
                 observed_statuses=dict(sorted(counts.items())),decisions_sha256=checksum.hexdigest(),
                 sha256={p.name:digest(p) for p in (Path(__file__),sequence,*provider.values())})
    (HERE/"broad_sequence_check.json").write_text(json.dumps(results,indent=2)+"\n")
    print(results)


if __name__=="__main__":main()
