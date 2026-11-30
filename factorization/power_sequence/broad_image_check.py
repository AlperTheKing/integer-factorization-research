"""Check every wheel image, coverage bit and exact returned divisor independently."""
from collections import Counter
import ctypes as C
from hashlib import sha256
import json
from math import gcd, isqrt, prod
from pathlib import Path
import platform
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"power_decomposition"))
from rust_check import Mpz, Z, function

OUT=Path("/tmp").resolve()/"factor-power-sequence"
BOUND=(1<<28)-1
SUFFIX="dylib" if platform.system()=="Darwin" else "so"


def factors(n):
    answer=[]
    p=2
    while p*p<=n:
        if n%p==0:
            pp=1
            while n%p==0:
                pp*=p;n//=p
            answer.append((p,pp))
        p=3 if p==2 else p+2
    if n>1:answer.append((n,n))
    return answer


def check_tables(path,receipt):
    source=path.read_text()
    assert sha256(path.read_bytes()).hexdigest()==receipt["source_table"]
    wheels=[]
    counts=Counter()
    for s in source.splitlines():
        if not s.startswith("Wheel {"):continue
        e,m=map(int,re.search(r'e:(\d+), modulus:(\d+)',s).groups())
        vals=[int(x) for x in s.split('image:&[')[1].split(']')[0].split(',')]
        assert vals==sorted(set(vals)) and 0<vals[0]<=vals[-1]<m
        coordinates=factors(m)
        size=1
        for p,pp in coordinates:
            phi=pp-pp//p
            if p==2 and pp>=8:
                # Enumerate the local noncyclic group, including both signs.
                loc={pow(x,e,pp) for x in range(1,pp,2)}
                assert all(x%pp in loc for x in vals)
                size*=len(loc)
            else:
                power=phi//gcd(phi,e)
                assert all(pow(x,power,pp)==1 for x in vals)
                size*=power
        assert size==len(vals)
        assert [p for p,_ in coordinates]==sorted(map(int,s.split("primes:&[")[1].split("]")[0].split(",")))
        fs=list(map(int,re.findall(r'Filter \{ prime:(\d+)',s)))
        wheels.append((e,m,fs,len(vals)*((BOUND+m-1)//m)))
        counts["image_elements"]+=len(vals)
    for s in source.splitlines():
        if s.startswith("static C_"):
            q,h=map(int,re.search(r'static C_(\d+)_(\d+)',s).groups())
            arr=map(int,s.split('= [')[1].split(']')[0].split(','))
            assert list(arr)==[pow(x,(q-1)//h,q) for x in range(q)]
            counts["color_entries"]+=q
    for mode,r in enumerate(receipt["schedules"]):
        words=list(map(int,re.search(rf"static WORDS{mode}: &\[u64\] = &\[([^\]]+)\]",source).group(1).split(",")))
        rules=source.split(f"static MODE{mode}: &[Rule] = &[\n")[1].split("];")[0].splitlines()
        degrees=[];visits=0
        for rule in rules:
            wi,src,extra=re.search(r'wheel:(\d+), source:(\d+), extra:\[([^\]]+)\]',rule).groups()
            e,m,fs,steps=wheels[int(wi)]
            assert words[int(src)]%m==0 and all(words[int(j)]%q==0 for j,q in zip(extra.split(","),fs))
            visits+=steps;degrees.append(e)
        assert degrees==r["degrees"] and visits==r["visits"]
        assert [k for k in range(2,129) if any(k%e==0 for e in degrees)]==r["covered"]
        assert all(0<w<1<<64 for w in words) and len(words)==r["max_big_reductions"]
        counts["wheels_audited"]+=len(degrees)
    return counts


def verify():
    rec=json.loads((HERE/"broad_image_build.json").read_text())
    counts=check_tables(OUT/"broad_tables.rs",rec)
    binary=OUT/f"libbroad.{SUFFIX}"
    assert sha256(binary.read_bytes()).hexdigest()==rec["sha256"][binary.name]
    lib=C.CDLL(str(binary)); g=C.CDLL(f"/opt/homebrew/opt/gmp/lib/libgmp.{SUFFIX}")
    init=function(g,"__gmpz_init",[Z],None); clear=function(g,"__gmpz_clear",[Z],None)
    put=function(g,"__gmpz_set_str",[Z,C.c_char_p,C.c_int],C.c_int)
    get=function(g,"__gmpz_get_ui",[Z],C.c_ulong)
    equal=function(g,"__gmpz_cmp",[Z,Z],C.c_int)
    probe=function(lib,"pp_hidden",[Z,Z,C.c_uint],C.c_int)
    setup=function(lib,"pp_hidden_init_mode",[C.c_uint],C.c_int)
    assert setup(0)==setup(1)==1 and setup(2)==0
    n,out,original=Mpz(),Mpz(),Mpz()
    for z in (n,out,original):init(z)
    def test(N,mode,family,expected=None,alias=False):
        assert put(n,format(N,"x").encode(),16)==0
        assert put(out,b"123",10)==0
        dest=n if alias else out
        assert put(original,format(N if alias else 123,"x").encode(),16)==0
        status=probe(dest,n,mode)
        assert status in (0,1)
        value=get(dest) if status else 0
        if status: assert 1<value<N and value<=BOUND and N%value==0
        else: assert equal(original,dest)==0
        if expected is not None:assert value==expected,(N.bit_length(),mode,value,expected)
        counts[family]+=1
        return value
    try:
        largest=next(p for p in range(BOUND,1,-2) if factors(p)==[(p,p)])
        q=(1<<31)-1
        assert factors(q)==[(q,q)]
        for mode,summary in enumerate(rec["schedules"]):
            for e in range(2,129):
                # With both labels prime and q above B, the only bounded divisor
                # is largest. Neither prime divides any of the wheel moduli.
                expected=largest if e in summary["covered"] else 0
                test(largest*q**e,mode,"coverage",expected,alias=(e%7==0))
            for k in (5,7,29,72,128):
                # Both primes exceed B; use two copies of known prime q.
                test(q**k,mode,"above",0)
            for N in range(1,513):
                primes=factors(N)
                test(N,mode,"small",0 if N==1 or primes==[(N,N)] else None,alias=N%11==0)
            for e in (7,36,63,127):
                assert test(3*q**e,mode,"nonunit")
                assert test(largest*(2*q)**e,mode,"nonunit")
        for args in ((None,n,0),(out,None,1),(out,n,2)):
            assert probe(*args)==-1;counts['invalid']+=1
    finally:
        for z in (n,out,original):clear(z)
    result=dict(counts=dict(counts),input_cases=sum(counts[k] for k in ('coverage','above','small','nonunit','invalid')),
                bound_edge_prime=largest,sha256={p.name:sha256(p.read_bytes()).hexdigest() for p in (binary,Path(__file__))})
    (HERE/"broad_image_check.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)

if __name__=="__main__":
    verify()
