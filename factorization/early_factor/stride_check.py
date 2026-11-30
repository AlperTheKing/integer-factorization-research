"""Check native multiplicative trace collisions by a second, ordinary power calculation."""
from collections import Counter
import ctypes as C
import json,math,os,random,subprocess
from pathlib import Path
from fresh_ordinary import HERE,STAGES,SELECT,read_rows,digest
from stride_build import DEST
import compare

class Mpz(C.Structure):
    _fields_=[("alloc",C.c_int),("size",C.c_int),("data",C.POINTER(C.c_ulong))]
P=C.POINTER(Mpz)
gmp=C.CDLL("/opt/homebrew/opt/gmp/lib/libgmp.dylib")
init=getattr(gmp,"__gmpz_init_set_str");init.argtypes=[P,C.c_char_p,C.c_int];init.restype=C.c_int
clear=getattr(gmp,"__gmpz_clear");clear.argtypes=[P]
get=getattr(gmp,"__gmpz_get_str");get.argtypes=[C.c_char_p,C.c_int,P];get.restype=C.c_char_p
lib=C.CDLL(str(DEST/"libstride.dylib"))
lib.stride_setup.restype=C.c_void_p
lib.stride_clear.argtypes=[C.c_void_p]
lib.stride_factor.argtypes=[C.c_void_p,P,C.c_uint32,P];lib.stride_factor.restype=C.c_bool
M=math.lcm(*range(1,257))

def expected(n,mode):
    b=n.bit_length()
    stride={1:65,2:n,3:math.isqrt(1<<(2*b-1))|1}[mode]
    z=pow(2,M,n)
    babies=[pow(z,j,n) for j in range(33)]
    saturated=0
    for i in range(33):
        x=pow(z,i*stride,n)
        # V(x)-V(y)=(x-y)(xy-1)/(xy); xy is a unit.
        terms=[((x-v)*(x*v-1))%n for v in (babies if i else babies[1:])]
        d=math.gcd(math.prod(terms),n)
        if 1<d<n:return d,saturated
        if d==n:
            saturated+=1
            for t in terms:
                g=math.gcd(t,n)
                if 1<g<n:return g,saturated
    return 0,saturated

def native(ctx,n,mode):
    value=Mpz(); out=Mpz()
    assert init(C.byref(value),hex(n)[2:].encode(),16)==0 and init(C.byref(out),b"0",10)==0
    try:
        found=lib.stride_factor(ctx,C.byref(value),mode,C.byref(out))
        return int(get(C.create_string_buffer(300),16,C.byref(out)),16) if found else 0
    finally:clear(C.byref(out));clear(C.byref(value))

def check():
    rng=random.Random(403271)
    small=[p for p in range(257,12000,2) if all(p%d for d in range(3,math.isqrt(p)+1,2))]
    ns=[p*q for p,q in (rng.sample(small,2) for _ in range(80))]
    ns.extend([101,257**2,563**3,587*1019,3**8,5*7*11])
    hist={int(v,16) for r in read_rows(SELECT/"challenge_routes.tsv") for v in r["operand_hex"].split(",") if v}
    ns.extend(n for n in sorted(hist) if 128<=n.bit_length()<=256)
    counts=Counter(); witnesses={}
    context=lib.stride_setup()
    try:
        for n in ns:
            for mode in (1,2,3):
                pred,saturated=expected(n,mode)
                result=native(context,n,mode)
                assert result==pred and (not result or n%result==0 and 1<result<n),(n,mode,pred,result)
                counts["oracle comparisons"]+=1
                counts["proper divisors"]+=bool(result)
                counts["misses"]+=not result
                counts["saturated products in oracle"]+=saturated
                if result:witnesses.setdefault(str(mode),dict(n=n,divisor=result))
    finally:lib.stride_clear(context)
    assert len(witnesses)==3 and counts["saturated products in oracle"]>0 and counts["misses"]>0
    # Native service on previous, independent labels. Do not time the future panel.
    cases=read_rows(SELECT/"challenge_inputs.tsv.gz")
    routes={r["id"]:r["operand_hex"] for r in read_rows(SELECT/"challenge_routes.tsv")}
    group=[c for c in cases if routes[c["id"]] and 128<=int(routes[c["id"]],16).bit_length()<=256][:5]
    group+=next([c] for c in cases if not routes[c["id"]])
    for mode,code in (("off",0),("usual",1),("operand",2),("width",3)):
        env=dict(os.environ,FACTOR_STRIDE=mode,RESIDUE_LIB=str(compare.RESIDUAL),PROBE_ROTATION_SEED="42919")
        r=subprocess.run([str(DEST/"checked"),"tifafull","1",str(compare.RUST),str(compare.A4)],
            env=env,input="".join(c["n_hex"]+"\n" for c in group),text=True,capture_output=True,check=True,timeout=25)
        lines=r.stdout.splitlines()
        assert lines[0].startswith("setup\t") and lines[-1].startswith("rss\t")
        for c,line in zip(group,lines[1:-1],strict=True):
            fields=line.split("\t")
            compare.validate(fields,c["factors"],int(c["max_exponent"]),int(c["n_hex"],16),"tifa")
            counts["complete native checks"]+=1
            counts["A4"]+=int(fields[7])
        entries=[v.split("\t") for v in r.stderr.splitlines() if v.startswith("STRIDE\t")]
        assert (len(entries)>=5 if code else len(entries)==0)
        for tag,operand,found,divisor in entries:
            n=int(operand,16);d,_=expected(n,code)
            assert (int(found)==bool(d)) and (not d or int(divisor)==d)
    data=dict(counts=counts,witnesses=witnesses,sha256={str(p):digest(p) for p in (Path(__file__),DEST/"driver",DEST/"libstride.dylib")})
    (HERE/"stride_check.json").write_text(json.dumps(data,indent=2)+"\n")
    print(counts)
if __name__=="__main__":check()
