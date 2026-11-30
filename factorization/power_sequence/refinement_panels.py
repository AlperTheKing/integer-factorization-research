"""Independent inputs for recovering a multiplier after a first divisor is found."""
import math
import random
from pathlib import Path
from panels import HERE, PREVIOUS, Pari, PARI_LIB, new_case, prime_in, read_rows, save_rows, squarefree

SEEDS={"c":2774179,"d":2774551}
FAMILIES=("fresh","repeated","above","above-repeated","two-exceptions","squarefree","uniform","exact")


def draw(rng,family,cell,oracle):
    if family=="squarefree":
        return squarefree(rng,cell,oracle)
    if family not in ("above-repeated","two-exceptions"):
        return new_case(rng,family,cell,oracle)
    used=set()
    def prime(bits):
        for _ in range(100):
            t=prime_in(1<<(bits-1),(1<<bits)-1,rng,oracle)
            if t and t not in used:
                used.add(t)
                return t
        raise ArithmeticError("failed to draw prime")
    s=prime((21,23,25,27)[cell])
    q=prime(29)
    k=rng.randint(5,96)
    if family=="above-repeated":
        factors={s:k+1,q:k}
        base=s*q
    else:
        p=prime(23)
        factors={s:1,p:k,q:k+2}
        base=p*q
    return math.prod(t**e for t,e in factors.items()),factors,s,base,k


def main():
    seen={r["n_hex"] for path in
          [*(PREVIOUS/f"{s}_inputs.tsv.gz" for s in ("first","repeat","route1","route2","witness1","witness2")),
           *(HERE/f"{s}_inputs.tsv.gz" for s in ("a","b"))] for r in read_rows(path)}
    assert len(seen)==1188
    oracle=Pari(PARI_LIB)
    try:
        for name,seed in SEEDS.items():
            rows=[]
            for family in FAMILIES:
                for cell in range(4):
                    for i in range(3):
                        rng=random.Random(f"valuation-factor-sequence-v1/{seed}/{family}/{cell}/{i}")
                        for _ in range(100):
                            stack=oracle.lib.get_avma()
                            try:
                                n,parts,s,base,k=draw(rng,family,cell,oracle)
                                assert math.prod(p**e for p,e in parts.items())==n
                                assert all(oracle.lib.isprime(oracle.lib.strtoi(str(p).encode())) for p in parts)
                            finally:
                                oracle.lib.set_avma(stack)
                            hx=f"{n:x}"
                            if hx not in seen:
                                break
                        else:
                            raise ValueError("repeated modulus")
                        seen.add(hx)
                        rows.append(dict(id=f"{name}-{family}-{cell}-{i}",role="warm" if i==2 else "formal",
                            cell=cell,family=family,bits=n.bit_length(),n_hex=hx,max_exponent=math.gcd(*parts.values()),
                            s=s,b=base,k=k,factors=",".join(f"{p:x}^{e}" for p,e in sorted(parts.items()))))
            save_rows(HERE/f"{name}_inputs.tsv.gz",rows)
            print(name,len(rows),flush=True)
    finally:
        oracle.lib.pari_close()


if __name__=="__main__":
    main()
