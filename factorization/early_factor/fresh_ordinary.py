"""Precommit two ordinary populations prior to independent proof of the labels."""
from hashlib import sha256,shake_256
import json,math,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
STAGES=HERE.parent/"siqs_stages"; SELECT=HERE.parent/"siqs_selection"
sys.path.insert(0,str(STAGES))
from population import PRIOR_FILES,PARI_LIB,Pari,read_rows,save_rows,freeze

PANELS={p:((176,192,208,224),8) for p in "uv"}
PANELS.update({p:((160,200,232,240),4) for p in "wx"})

def digest(p):return sha256(p.read_bytes()).hexdigest()
def draw():
    paths=(*PRIOR_FILES,STAGES/"fresh_inputs.tsv.gz",STAGES/"confirmation_inputs.tsv.gz",SELECT/"challenge_inputs.tsv.gz")
    seen={row["n_hex"] for p in paths for row in read_rows(p)}
    assert len(seen)==2164
    rows=[]
    for tag,(widths,count) in PANELS.items():
        for bits in widths:
            for i in range(count):
                ident=f"{tag}-{bits}-{i}"
                raw=shake_256(("early-groups-v1/"+ident).encode()).digest((bits+7)//8)
                n=(1<<(bits-1))|(int.from_bytes(raw,"big")% (1<<(bits-1)))
                s=f"{n:x}"
                assert s not in seen
                seen.add(s)
                rows.append(dict(id=ident,panel=tag,bits=bits,n_hex=s))
    return rows

def main(action):
    rows=draw()
    pins=dict(unique_previous=2164,source=digest(Path(__file__)),protocol=digest(HERE/"protocol.md"),
              panels={t:sha256("".join(r["n_hex"]+"\n" for r in rows if r["panel"]==t).encode()).hexdigest() for t in PANELS})
    path=HERE/"population.json"
    if action=="freeze":
        freeze(path,pins);return
    assert action=="label" and json.loads(path.read_text())==pins
    oracle=Pari(PARI_LIB)
    try:
        for r in rows:
            n=int(r["n_hex"],16)
            f=sorted(oracle.factors(n))
            assert len(f)==len({p for p,e in f}) and all(p in oracle.proved and e>0 for p,e in f)
            assert math.prod(p**e for p,e in f)==n
            r.update(factors=",".join(f"{p:x}^{e}" for p,e in f),max_exponent=math.gcd(*(e for p,e in f)))
        save_rows(HERE/"inputs.tsv.gz",rows);print(len(rows),len(oracle.proved))
    finally:oracle.lib.pari_close()
if __name__=="__main__": main(sys.argv[1])
