"""Freeze four unseen unconditional panels independently of the leaf training traces."""
from hashlib import sha256, shake_256
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STAGES = HERE.parent / "siqs_stages"
sys.path.insert(0, str(STAGES))
from population import PRIOR_FILES, PARI_LIB, Pari, read_rows, save_rows, freeze

PANELS = {p: ((192, 196, 200, 204), 8) for p in "qr"}
PANELS.update({p: ((160, 176, 208, 224), 5) for p in "st"})

def draw():
    prior = (*PRIOR_FILES, STAGES / "fresh_inputs.tsv.gz", STAGES / "confirmation_inputs.tsv.gz")
    seen = {row["n_hex"] for path in prior for row in read_rows(path)}
    assert len(seen) == 2060
    rows = []
    for panel, (sizes, count) in PANELS.items():
        for bits in sizes:
            for i in range(count):
                ident = f"{panel}-{bits}-{i}"
                raw = shake_256(("leaf-selection-r1/" + ident).encode()).digest((bits + 7) // 8)
                n = (1 << (bits-1)) | (int.from_bytes(raw, "big") % (1 << (bits-1)))
                encoded = f"{n:x}"
                assert encoded not in seen
                seen.add(encoded)
                rows.append(dict(id=ident, panel=panel, bits=bits, n_hex=encoded))
    return rows

def main(action):
    rows = draw()
    path = HERE / "challenge_population.json"
    pins = dict(prior=2060, rule=sha256(Path(__file__).read_bytes()).hexdigest(),
                protocol=sha256((HERE / "challenge_protocol.md").read_bytes()).hexdigest(),
                digests={p:sha256("".join(r["n_hex"]+"\n" for r in rows if r["panel"]==p).encode()).hexdigest() for p in PANELS})
    if action == "freeze":
        freeze(path,pins)
        return
    assert action == "label" and json.loads(path.read_text()) == pins
    oracle = Pari(PARI_LIB)
    try:
        for r in rows:
            n=int(r["n_hex"],16)
            f=sorted(oracle.factors(n))
            assert len(f)==len(set(p for p,e in f)) and all(p in oracle.proved and e>0 for p,e in f)
            assert math.prod(p**e for p,e in f)==n
            r.update(factors=",".join(f"{p:x}^{e}" for p,e in f),max_exponent=math.gcd(*(e for p,e in f)))
        save_rows(HERE/"challenge_inputs.tsv.gz",rows)
        print(len(rows),"integers,",len(oracle.proved),"distinct proven primes")
    finally:
        oracle.lib.pari_close()

if __name__ == "__main__":
    main(sys.argv[1])
