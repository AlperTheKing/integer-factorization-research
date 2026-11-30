"""Differential checks of promoted covers, original-gcd rescue, and the complete A4 caller."""
import ctypes as C
from collections import Counter
import json,math,os,random,re,subprocess
from primitive_build import DEST,HERE,ident
from stride_check import Mpz,P,init,clear,get,expected,M
from fresh_ordinary import read_rows,SELECT
import compare
NAMES=("dense65","denseN","primitive65","primitiveN","scaled65","scaledN","primes65","paired65","paired_short65")
L=math.lcm(*range(1,33))
U=2112
def isprime(n):return n>1 and all(n%p for p in range(2,math.isqrt(n)+1))
R=math.prod(max(p**e for e in range(1,15) if p**e<=U) for p in range(2,46) if isprime(p))
DENSE=[(i,j) for i in range(33) for j in range(33) if i+j]
RAYS=[(i,j) for i,j in DENSE if math.gcd(i,j)==1]
PACKED=[tuple(map(int,m)) for m in re.findall(r"\((\d+),\s*(\d+)\)",(HERE/"primitive_math_pairs.rs").read_text())]
E=json.loads((HERE/"primitive_math_degree.json").read_text())["paired201"]["minimum"]

def terms(n,h,s):
    a=[pow(h,i*s,n) for i in range(33)]
    b=[pow(h,j,n) for j in range(33)]
    return lambda i,j: ((a[i]-b[j])*(a[i]*b[j]-1))%n
def oracle(n,mode):
    s=n if mode in (2,4,6) else 65
    if mode in (1,2):ex=1;grid=DENSE
    elif mode in (3,4):ex=L;grid=RAYS
    elif mode in (5,6):
        ex=L//32
        grid=[(i*(1<<(32//max(i,j)).bit_length()-1),j*(1<<(32//max(i,j)).bit_length()-1)) for i,j in RAYS]
    else:
        ex=E if mode==9 else R
        grid=PACKED if mode in (8,9) else [(i,j) for i,j in DENSE if (i,j)==(0,1) or any(x>45 and isprime(x) for x in (abs(65*i-j),65*i+j))]
    h=pow(2,M,n)
    if h==1:return 0,0
    v=terms(n,pow(h,ex,n),s)
    values=[v(i,j) for i,j in grid]
    product=1
    for x in values:product=(product*x)%n
    g=math.gcd(product,n)
    if g<n:return (0 if g==1 else g),0
    to_scan=[]
    for k,x in enumerate(values):
        d=math.gcd(n,x)
        if 1<d<n:return d,0
        if d==n and 3<=mode<=6:to_scan.append(RAYS[k])
    if mode<=2:return 0,0
    old=terms(n,h,s)
    search=DENSE if mode>=7 else [
        (d*i,d*j) for i,j in to_scan for d in range(1,32//max(i,j)+1)]
    for it,(i,j) in enumerate(search,1):
        d=math.gcd(n,old(i,j))
        if 1<d<n:return d,it
    return 0,len(search)
def main():
    lib=C.CDLL(str(DEST/"libcover.dylib"))
    lib.primitive_setup.argtypes=[C.c_uint];lib.primitive_setup.restype=C.c_void_p
    lib.primitive_clear.argtypes=[C.c_void_p]
    lib.primitive_factor.argtypes=[C.c_void_p,P,C.c_uint,P,C.POINTER(C.c_size_t)]
    lib.primitive_factor.restype=C.c_bool
    powers=re.search(r"SHORT65_PRIME_POWERS: &\[usize\] = &\[([\d,\s]+)\]",(HERE/"primitive.rs").read_text()).group(1)
    assert math.prod(map(int,powers.split(",")))==E
    degrees={E*abs(65*i+sign*j) for i,j in PACKED for sign in (-1,1)}
    assert all(any(d%t==0 for d in degrees) for t in range(1,U+1))
    plan={m:lib.primitive_setup(m) for m in range(1,len(NAMES)+1)}
    assert all(plan.values()) and not lib.primitive_setup(0) and not lib.primitive_setup(len(NAMES)+1)
    rng=random.Random(978822);primes=[p for p in range(1501,37000) if isprime(p)]
    cases=[p*q for (p,q) in (rng.sample(primes,2) for _ in range(70))]
    cases.extend([3**13,32077*22501,563**3,257**2,7919,5*7*11])
    witness=147573952589676414947*5534023222112865560477
    assert math.isqrt(600*witness+71**2)**2==600*witness+71**2
    cases.append(witness)
    cases.extend(int(r["operand_hex"],16) for r in read_rows(HERE/"profile_cases.tsv") if 128<=int(r["operand_bits"])<=256)
    counts=Counter();details=[]
    try:
        for n in cases:
            value=Mpz();out=Mpz();init(C.byref(value),str(n).encode(),10);init(C.byref(out),b"0",10)
            try:
                got={}
                for m in plan:
                    actual,num=oracle(n,m);calls=C.c_size_t(0)
                    hit=lib.primitive_factor(plan[m],C.byref(value),m,C.byref(out),C.byref(calls))
                    f=int(get(C.create_string_buffer(300),10,C.byref(out))) if hit else 0
                    assert f==actual and calls.value==num and (not f or n%f==0 and 1<f<n),(n,m,actual,f,num,calls.value)
                    got[m]=f
                    counts["oracle_comparisons"]+=1;counts["proper"]+=bool(f);counts["rescued"]+=bool(f and calls.value)
                    counts["saturated_rescue_executed"]+=bool(calls.value)
                for old,modes in ((1,(3,5,7,8,9)),(2,(4,6))):
                    assert not got[old] or all(got[m] for m in modes)
                    assert bool(got[old])==bool(expected(n,old)[0])
                if n in (3**13,32077*22501,witness):details.append(dict(n=str(n),divisors=got))
            finally:clear(C.byref(out));clear(C.byref(value))
    finally:
        for v in plan.values():lib.primitive_clear(v)
    assert counts["rescued"]>=6
    # The unconditioned request path and a validated arithmetic witness.
    group=read_rows(SELECT/"challenge_inputs.tsv.gz")[:4]
    p,q=147573952589676414947,5534023222112865560477
    group.append(dict(n_hex=f"{witness:x}",factors=f"{p:x}^1,{q:x}^1",max_exponent=1))
    for name in ("off",*NAMES):
        env=dict(os.environ,FACTOR_COVER=name,RESIDUE_LIB=str(compare.RESIDUAL),PROBE_ROTATION_SEED="42919")
        proc=subprocess.run([str(DEST/"driver"),"tifafull","1",str(compare.RUST),str(compare.A4)],
            env=env,text=True,input="".join(r["n_hex"]+"\n" for r in group),capture_output=True,check=True,timeout=15)
        for r,line in zip(group,proc.stdout.splitlines()[1:-1],strict=True):
            fields=line.split("\t")
            compare.validate(fields,r["factors"],int(r["max_exponent"]),int(r["n_hex"],16),"tifa")
            counts["complete_service_calls"]+=1;counts["A4"]+=int(fields[7])
    sources=[Path(__file__),DEST/"driver",DEST/"libcover.dylib",HERE/"primitive_math_pairs.rs",HERE/"primitive_math_degree.json"]
    (HERE/"primitive_check.json").write_text(json.dumps(dict(counts=counts,witnesses=details,
              hashes={str(p):ident(p) for p in sources}),indent=2)+"\n")
    print(counts)
if __name__=="__main__":
    from pathlib import Path
    main()
