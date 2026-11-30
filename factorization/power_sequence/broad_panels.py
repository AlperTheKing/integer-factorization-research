"""Freeze independent whole-input populations spanning the new multiplier bound."""
import math
import random
from panels import HERE, PREVIOUS, Pari, PARI_LIB, new_case, prime_in, read_rows, save_rows, squarefree

SEEDS={"e":2916739,"f":2917193}
FAMILIES=("small-repeated","above20","large-base","composite-multiplier","above28",
          "prime-degree","uniform","squarefree","exact")


def make_case(rng,family,cell,oracle):
    if family=="squarefree":
        return squarefree(rng,cell,oracle)
    if family in ("small-repeated","above20","uniform","exact"):
        return new_case(rng,{"small-repeated":"repeated","above20":"above"}.get(family,family),cell,oracle)
    used=set()
    def prime(bits):
        for _ in range(128):
            p=prime_in(1<<(bits-1),(1<<bits)-1,rng,oracle)
            if p and p not in used:
                used.add(p)
                return p
        raise ArithmeticError("failed prime generation")
    k=rng.choice((97,101,103,107,109,113,127,131,137,149)) if family=="prime-degree" else rng.randint(5,96)
    p,q=prime(31),prime(33)
    factors={p:k,q:k}
    if family=="composite-multiplier":
        bits=(10,12,13,14)[cell]
        s1,s2=prime(bits),prime(bits)
        s=s1*s2
        factors[s1]=factors[s2]=1
    else:
        bits=(29,31,33,35)[cell] if family=="above28" else (21,23,25,27)[cell]
        s=prime(bits)
        factors[s]=1
    return s*(p*q)**k,factors,s,p*q,k


def main():
    history=[*(PREVIOUS/f"{n}_inputs.tsv.gz" for n in ("first","repeat","route1","route2","witness1","witness2")),
             *(HERE/f"{n}_inputs.tsv.gz" for n in "abcd")]
    seen={r["n_hex"] for path in history for r in read_rows(path)}
    assert len(seen)==1380
    oracle=Pari(PARI_LIB)
    try:
        for name,seed in SEEDS.items():
            cases=[]
            for family in FAMILIES:
                for cell in range(4):
                    for i in range(3):
                        rng=random.Random(f"broad-power-image-v1/{seed}/{family}/{cell}/{i}")
                        for _ in range(100):
                            sp=oracle.lib.get_avma()
                            try:
                                n,parts,s,b,k=make_case(rng,family,cell,oracle)
                                assert n==math.prod(p**v for p,v in parts.items())
                                assert all(oracle.lib.isprime(oracle.lib.strtoi(str(p).encode())) for p in parts)
                            finally:
                                oracle.lib.set_avma(sp)
                            hx=f"{n:x}"
                            if hx not in seen:
                                break
                        else:
                            raise ArithmeticError("duplicate modulus")
                        seen.add(hx)
                        cases.append(dict(id=f"{name}-{family}-{cell}-{i}",role="warm" if i==2 else "formal",
                            cell=cell,family=family,bits=n.bit_length(),n_hex=hx,max_exponent=math.gcd(*parts.values()),
                            s=s,b=b,k=k,factors=",".join(f"{p:x}^{v}" for p,v in sorted(parts.items()))))
            save_rows(HERE/f"{name}_inputs.tsv.gz",cases)
            print(name,len(cases),flush=True)
    finally:
        oracle.lib.pari_close()


if __name__=="__main__":
    main()
