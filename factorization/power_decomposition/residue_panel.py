"""Create new complete factorization inputs and prove every prime label."""
from pathlib import Path
import math
import random
import panel
from panel_paths import PARI_LIB
from trace_check_atoms import Pari
from study import read_rows, save_rows

HERE = Path(__file__).resolve().parent
SEEDS = {"witness1":2535781, "witness2":2536157}
FAMILIES = ("fresh", "repeated", "above", "exact", "uniform", "short", "constructive")


def new_case(rng, family, cell, oracle):
    if family in ("short","uniform"):
        width = ((76,88,100,112) if family=="short" else (192,196,200,204))[cell]
        n = rng.randrange(1 << (width-1), 1 << width)
        return n, dict(oracle.factors(n)), 0, 0, 0
    used = set()
    def prime(bits):
        for _ in range(100):
            p = panel.prime_in(1 << (bits-1), (1 << bits)-1,rng,oracle)
            if p and p not in used:
                used.add(p)
                return p
        raise ArithmeticError("prime generation exhausted")
    k = (24,60,84,120)[cell] if family=="constructive" else rng.randint(5,96)
    sbits = (21,23,25,27)[cell] if family=="above" else (13,15,17,19)[cell]
    s = 1 if family=="exact" else prime(sbits)
    p = s if family=="repeated" else prime(23)
    q = prime(29)
    factors = {p:k,q:k}
    if s!=1:
        factors[s] = 1+factors.get(s,0)
    return s*(p*q)**k, factors, s, p*q, k


def generate():
    seen = {int(r["n_hex"],16) for name in ("first","repeat","route1","route2")
            for r in read_rows(HERE/f"{name}_inputs.tsv.gz")}
    assert len(seen)==740
    oracle = Pari(PARI_LIB)
    try:
        for name,seed in SEEDS.items():
            cases = []
            for family in FAMILIES:
                for cell in range(4):
                    for i in range(5):
                        rng = random.Random(f"hidden-power/{seed}/{family}/{cell}/{i}")
                        for _ in range(100):
                            stack=oracle.lib.get_avma()
                            try:
                                n,parts,s,b,k=new_case(rng,family,cell,oracle)
                                assert all(oracle.lib.isprime(oracle.lib.strtoi(str(p).encode())) for p in parts)
                                assert math.prod(p**e for p,e in parts.items())==n
                            finally:
                                oracle.lib.set_avma(stack)
                            if n not in seen:
                                break
                        else:
                            raise ArithmeticError("duplicate input")
                        seen.add(n)
                        cases.append(dict(id=f"{name}-{family}-{cell}-{i}",role="formal" if i<4 else "warm",
                            cell=cell,family=family,bits=n.bit_length(),n_hex=f"{n:x}",
                            max_exponent=math.gcd(*parts.values()),s=s,b=b,k=k,
                            factors=",".join(f"{p:x}^{e}" for p,e in sorted(parts.items()))))
            save_rows(HERE/f"{name}_inputs.tsv.gz",cases)
            print(name,len(cases),len(seen),flush=True)
    finally:
        oracle.lib.pari_close()

if __name__=="__main__":
    generate()
