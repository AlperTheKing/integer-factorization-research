"""Check mapped controls against the original full tables and known prime factors."""
import argparse
import ctypes as ct
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from mapped_prime_build import HERE, OUT, BINARY, file_sha
from wide_reference_check import Adapter, next_prime
from sequence_check import Mpz, Z, function, digest, UINT, INT


def bad_table(library):
    a=Adapter(library)
    if (a.init(0),a.init(1))!=(-1,-1):
        raise ValueError("unexpected acceptance of a malformed file")


def malformed(library):
    magic=b"PRIM28M1"
    limits=[256,4096,65536,1048576,16777216,268435455]
    words=[1,0x0102030405060708,64,8,6,248]
    for i,limit in enumerate(limits):words.extend([limit,200+8*i,1])
    rows={}
    for tag,idx,val in (("version",0,7),("endian",1,0),("limb_bits",2,32),("entry_count",4,7),
                        ("file_size",5,123),("wrong_limit",6,127),("misaligned",7,203),
                        ("zero_length",8,0),("last_overflow",23,2**64-1)):
        bad=words[:];bad[idx]=val
        rows[tag]=struct.pack("=8s24Q",magic,*bad)+struct.pack("=6Q",*([2]*6))
    header=struct.pack("=8s24Q",magic,*words)
    rows["short_header"]=header[:73]
    rows["zero_high_limb"]=header+struct.pack("=6Q",2,2,2,2,2,0)
    rows["wrong_v2"]=header+struct.pack("=6Q",2,2,2,2,2,4)
    with tempfile.TemporaryDirectory() as td:
        for key,data in rows.items():
            path=Path(td)/key
            path.write_bytes(data)
            run_child(library,path)
        run_child(library,Path(td)/"absent")
    return len(rows)+1


def run_child(library,case):
    subprocess.run([sys.executable,"-B",str(Path(__file__)),"--invalid-child",str(library)],
                   env={**os.environ,"SEQUENCE_PRIMORIAL_FILE":str(case)},check=True,timeout=10)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,default=OUT)
    ap.add_argument("--invalid-child",type=Path)
    a=ap.parse_args()
    if a.invalid_child:
        bad_table(a.invalid_child)
        return
    out=a.out.resolve()
    path=out/BINARY
    receipt=json.loads((HERE/"mapped_prime_generation.json").read_text())
    built=json.loads((HERE/"mapped_prime_build.json").read_text())
    assert digest(path)==built["sha256"][path.name]
    table=Path(receipt["table"])
    assert file_sha(table)==receipt["sha256"]
    os.environ["SEQUENCE_PRIMORIAL_FILE"]=str(table)
    mapped=Adapter(path)
    ref_receipt=json.loads((HERE/"wide_reference_build.json").read_text())
    refs=[out/("libwide_ref."+path.suffix[1:]),out/("libwide_batch."+path.suffix[1:])]
    for p in refs:assert digest(p)==ref_receipt["sha256"][p.name]
    prefix,whole=map(Adapter,refs)
    assert mapped.init(0)==mapped.init(1)==prefix.init(2)==whole.init(1)==1
    assert mapped.init(2)==-1
    mapped_bytes=function(mapped.library,"pp_mapped_bytes",[UINT],ct.c_size_t)
    limb_bytes=function(mapped.library,"pp_mapped_limbs_bytes",[UINT],ct.c_size_t)
    last=receipt["levels"][-1]
    page=os.sysconf("SC_PAGESIZE")
    assert mapped_bytes(0)==receipt["file_bytes"]
    assert mapped_bytes(1)==receipt["file_bytes"]-(last["offset"]//page)*page
    assert limb_bytes(0)==receipt["file_bytes"]-receipt["header_bytes"]
    assert limb_bytes(1)==last["limbs"]*8

    gmp=ct.CDLL("/opt/homebrew/opt/gmp/lib/libgmp.dylib")
    init=function(gmp,"__gmpz_init",[Z],None); clear=function(gmp,"__gmpz_clear",[Z],None)
    load=function(gmp,"__gmpz_set_str",[Z,ct.c_char_p,INT],INT)
    get=function(gmp,"__gmpz_get_str",[ct.c_void_p,INT,Z],ct.c_void_p)
    n,d=Mpz(),Mpz();init(n);init(d)
    limit=2**28-1
    low,high=next_prime(limit,-1),next_prime(limit+1,1)
    cases=[{}, {2:1},{3:1},{5:1},{3:9},{2:1,3:1},{3:3,5:2},{5:1,7:1,11:1},
           {257:3,1009:6},{65537:2,1048583:6},{low:2,high:3},{low:1},{high:1},
           {high:1,2147483647:1},{high:1,low:1,13:5},{low:5,2147483647:2},
           {65537:60,67108859:1,2147483647:60},{17:1,31:1,1009:1,65521:1,high:4}]
    compared=aliases=0
    try:
        for parts in cases:
            v=math.prod(p**e for p,e in parts.items())
            inside=sorted(p for p in parts if p<=limit)
            prefix_d=inside[0] if inside and inside[0]<v else 0
            whole_d=math.prod(inside)
            if whole_d in (1,v):whole_d=0
            buf=ct.create_string_buffer(len(format(v,"x"))+32)
            for solver,mode,want in ((mapped,0,prefix_d),(prefix,2,prefix_d),
                                       (mapped,1,whole_d),(whole,1,whole_d)):
                assert load(n,format(v,"x").encode(),16)==0 and load(d,b"911",10)==0
                assert solver.call(d,n,mode)==bool(want)
                get(buf,16,d);assert int(buf.value,16)==(want or 911)
                compared+=1
            if inside:
                for mode,want in ((0,prefix_d),(1,whole_d)):
                    assert load(n,format(v,"x").encode(),16)==0
                    assert mapped.call(n,n,mode)==bool(want)
                    get(buf,16,n);assert int(buf.value,16)==(want or v)
                    aliases+=1
        assert mapped.call(None,n,0)==mapped.call(d,None,1)==mapped.call(d,n,2)==-1
    finally:
        clear(n);clear(d)
    invalid=malformed(path)
    result=dict(inputs=len(cases),original_and_mapped_output_checks=compared,inplace_checks=aliases,
                rejected_file_fixtures=invalid,mapped_span_bytes=[mapped_bytes(i) for i in (0,1)],
                logical_limb_bytes=[limb_bytes(i) for i in (0,1)],file_sha256=receipt["sha256"],
                sha256={p.name:digest(p) for p in (Path(__file__),path,*refs)})
    (HERE/"mapped_prime_check.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)


if __name__=="__main__":main()
