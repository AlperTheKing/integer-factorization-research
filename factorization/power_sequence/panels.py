"""Generate two disjoint arithmetic benchmarks and independently prove their labels."""
import math
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "power_decomposition"
sys.path.insert(0, str(PREVIOUS))
from residue_panel import new_case, Pari, PARI_LIB, read_rows, save_rows
from panel import prime_in

SEEDS = {"a": 2661517, "b": 2661839}
FAMILIES = ("fresh", "repeated", "above", "uniform", "short", "squarefree", "exact")
SMALL_PRIMES = [p for p in range(2,998) if all(p%d for d in range(2,math.isqrt(p)+1))]


def squarefree(rng, cell, oracle):
    """One 89-bit prime and distinct small primes, reaching each target width."""
    target=(256,512,768,1024)[cell]
    p=prime_in(1<<88,(1<<89)-1,rng,oracle)
    if p is None:
        raise ArithmeticError("no prime found")
    pool=SMALL_PRIMES[:]
    rng.shuffle(pool)
    parts={p:1}
    n=p
    for q in pool:
        parts[q]=1
        n*=q
        if n.bit_length()>=target:
            break
    assert target<=n.bit_length()<target+10
    return n,parts,0,0,0


def generate():
    history=("first","repeat","route1","route2","witness1","witness2")
    seen={r["n_hex"] for name in history for r in read_rows(PREVIOUS/f"{name}_inputs.tsv.gz")}
    assert len(seen)==1020
    cert=Pari(PARI_LIB)
    try:
        for name,seed in SEEDS.items():
            rows=[]
            for family in FAMILIES:
                for cell in range(4):
                    for i in range(3):
                        rng=random.Random(f"exact-power-sequence-v1/{seed}/{family}/{cell}/{i}")
                        for _ in range(100):
                            stack=cert.lib.get_avma()
                            try:
                                if family=="squarefree":
                                    n,factors,s,base,k=squarefree(rng,cell,cert)
                                else:
                                    n,factors,s,base,k=new_case(rng,family,cell,cert)
                                assert n==math.prod(p**e for p,e in factors.items())
                                assert all(cert.lib.isprime(cert.lib.strtoi(str(p).encode())) for p in factors)
                            finally:
                                cert.lib.set_avma(stack)
                            hx=f"{n:x}"
                            if hx not in seen:
                                break
                        else:
                            raise ValueError("exhausted new inputs")
                        seen.add(hx)
                        rows.append(dict(id=f"{name}-{family}-{cell}-{i}",role="warm" if i==2 else "formal",
                            cell=cell,family=family,bits=n.bit_length(),n_hex=hx,max_exponent=math.gcd(*factors.values()),
                            s=s,b=base,k=k,factors=",".join(f"{p:x}^{e}" for p,e in sorted(factors.items()))))
            save_rows(HERE/f"{name}_inputs.tsv.gz",rows)
            print(name,len(rows),flush=True)
    finally:
        cert.lib.pari_close()


if __name__=="__main__":
    generate()
