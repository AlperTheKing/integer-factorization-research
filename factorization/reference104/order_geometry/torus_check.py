"""Check native probes by exponentiation in Z/nZ[e]/(e^2-a e-1)."""
import argparse
import csv
import ctypes
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
M = math.lcm(*range(1,97))
ODD = M // 64
STAGES = ("negfixed", "negjac", "negplain", "negfixedwheel", "negwheel")

def arithmetic(n, a):
    def mul(u,v):
        x,y=u
        b,c=v
        return ((x*b+y*c)%n,(x*c+y*b+a*y*c)%n)
    def power(u,k):
        z=(1,0)
        for bit in bin(k)[2:]:
            z=mul(z,z)
            if bit=="1":
                z=mul(z,u)
        return z
    def trace(u):
        return (2*u[0]+a*u[1])%n
    return mul,power,trace

def base(n, factors, adapt):
    for a in range(1,25 if adapt else 2):
        d=a*a+4
        g=math.gcd(n,d)
        if 1<g<n:
            return 0,g
        # Euler's criterion at independently known prime factors.
        sign=1
        for p in factors:
            t=pow(d%p,(p-1)//2,p)
            sign*= -1 if t==p-1 else t
        if sign==-1:
            return a,0
    return 1,0

def oracle(n, factors, stage):
    if n%2==0:
        return 2 if n>2 else 0
    a,f=base(n,factors,"fixed" not in stage)
    if f:
        return f
    mul,power,tr=arithmetic(n,a)
    u=power((0,1),2*ODD)
    chain=[]
    for i in range(7):
        chain.append(tr(u))
        if i!=6:
            u=mul(u,u)
    times=tr(u)
    def proper(x): return x if 1<x<n else 0
    if stage=="negplain":
        return proper(math.gcd(n,times-2))
    d=math.gcd(n,(times-2)*(times+2))
    if proper(d):
        return d
    if d==n:
        for v in chain:
            for value in (v-2,v+2):
                if f:=proper(math.gcd(n,value)):
                    return f
    if "wheel" not in stage:
        return 0
    baby=[tr(power(u,j)) for j in (1,7,11,13)]
    step=power(u,30)
    giant=(1,0)
    terms=[]
    for k in range(55):
        terms.extend(tr(giant)-v for v in baby)
        giant=mul(giant,step)
    for i in range(0,len(terms),32):
        block=terms[i:i+32]
        d=math.gcd(n,math.prod(block))
        if proper(d):
            return d
        if d==n:
            for v in block:
                if f:=proper(math.gcd(n,v)):
                    return f
    return 0

def primes_of(n):
    f=[]
    k=2
    while k*k<=n:
        while n%k==0:
            f.append(k)
            n//=k
        k+=1
    if n>1:
        f.append(n)
    return f

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("library",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    path=args.library.resolve()
    dll=ctypes.CDLL(str(path))
    call=dll.cross_probe
    call.argtypes=(ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p)
    call.restype=ctypes.c_int
    def observe(stage,n):
        out=ctypes.create_string_buffer(40)
        rc=call(stage.encode(), f"{n:x}".encode(),out)
        if rc==0 and not out.value: return 0
        assert rc==1 and out.value,(stage,n,rc,out.value)
        f=int(out.value,16)
        assert 1<f<n and n%f==0
        return f
    cases={n:primes_of(n) for n in range(2,1501)}
    for fs in ([2**61-1]*2,[2**64-59]*2,[2**127-1],[2**61-1,2**31-1],[3,2**89-1]):
        cases[math.prod(fs)]=fs
    source=HERE.parent/"pairproof/inputs.tsv"
    sample=[r for r in csv.DictReader(source.open(),delimiter="\t") if r["panel"]=="e" and int(r["idx"])<2]
    assert len(sample)==24
    for r in sample:
        p,q=(int(r[k],16) for k in ("p_hex","q_hex"))
        cases[p*q]=[p,q]
    tallies=Counter()
    for n,fs in cases.items():
        for stage in STAGES:
            expect=oracle(n,fs,stage)
            native=observe(stage,n)
            assert native==expect,(stage,n,expect,native)
            tallies[stage]+=bool(native)
    # Six small primes show both splitting orientations; D=5 at 11 and 13
    # includes a final-endpoint saturation whose dyadic signed gcd splits.
    assert observe("negplain",143)==0 and observe("negjac",143)==11
    assert call(b"unknown",b"2",ctypes.create_string_buffer(40))==-1
    assert call(b"negjac",b"xxx",ctypes.create_string_buffer(40))==-1
    assert call(b"negjac",b"1",ctypes.create_string_buffer(40))==-1
    info=dict(inputs=len(cases),valid_calls=len(cases)*len(STAGES),exhaustive_through=1500,
              stage_hits=dict(tallies),negative_api_checks=3,witness={"n":143,"negjac":11,"negplain":0},
              hashes={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in (path,Path(__file__),source)})
    args.output.write_text(json.dumps(info,indent=2)+"\n")
    print(info["valid_calls"],"native calls matched the independent quadratic-ring oracle")
if __name__ == "__main__":
    main()
