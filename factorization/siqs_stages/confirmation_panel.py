"""Freeze new uniform integers for the combined solvers and library comparison."""
from hashlib import shake_256
import json
import math
import sys

from population import HERE, PRIOR_FILES, WIDTHS, PARI_LIB, Pari, read_rows, save_rows, freeze
from controls import sha


def draw():
    seen = {r["n_hex"] for f in (*PRIOR_FILES,HERE/"fresh_inputs.tsv.gz") for r in read_rows(f)}
    assert len(seen)==1996
    result=[]
    for panel in "op":
        for bits in WIDTHS:
            for i in range(8):
                ident=f"{panel}-{bits}-{i}"
                low = int.from_bytes(shake_256(("siqs-combined-v1/"+ident).encode()).digest((bits+7)//8),"big")
                n = (1 << (bits-1)) | (low & ((1 << (bits-1))-1))
                encoding=f"{n:x}"
                assert encoding not in seen
                seen.add(encoding)
                result.append(dict(id=ident,bits=bits,n_hex=encoding))
    return result


def main(action):
    cases=draw()
    pins=HERE/"confirmation_population.json"
    design=dict(values=[r["n_hex"] for r in cases],prior=1996,source=sha(HERE/"confirmation_panel.py"))
    if action=="freeze":
        freeze(pins,design)
        return
    assert action=="label" and json.loads(pins.read_text())==design
    oracle=Pari(PARI_LIB)
    try:
        for c in cases:
            n=int(c["n_hex"],16)
            f=sorted(oracle.factors(n))
            assert all(p in oracle.proved and e>0 for p,e in f) and math.prod(p**e for p,e in f)==n
            assert len(f)==len({p for p,e in f})
            c.update(max_exponent=math.gcd(*(e for p,e in f)),factors=",".join(f"{p:x}^{e}" for p,e in f))
        save_rows(HERE/"confirmation_inputs.tsv.gz",cases)
        print(len(cases),"new cases,",len(oracle.proved),"verified distinct primes")
    finally:
        oracle.lib.pari_close()


if __name__=="__main__":
    main(sys.argv[1])
