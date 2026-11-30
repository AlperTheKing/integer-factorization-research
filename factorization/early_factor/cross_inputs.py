"""Collect new uniform integers for the factorial holdout, excluding every previous ordinary panel."""
from hashlib import sha256,shake_256
import json,math,sys
from fresh_ordinary import HERE,STAGES,SELECT,PRIOR_FILES,Pari,PARI_LIB,read_rows,save_rows,freeze,digest

PANELS={p:((176,192,208,224),8) for p in ("aa","ab")}
PANELS.update({p:((160,200,232,240),4) for p in ("ac","ad")})
def draw():
    paths=(*PRIOR_FILES,STAGES/"fresh_inputs.tsv.gz",STAGES/"confirmation_inputs.tsv.gz",SELECT/"challenge_inputs.tsv.gz",HERE/"inputs.tsv.gz")
    seen={r["n_hex"] for p in paths for r in read_rows(p)}
    assert len(seen)==2260
    # Y/Z generation is deterministic and only its identities are needed for disjointness.
    from cover_holdout_population import draw as previous_draw
    prior=previous_draw()
    if isinstance(prior,tuple):prior=prior[0]
    for r in prior:
        assert r["n_hex"] not in seen
        seen.add(r["n_hex"])
    assert len(seen)==2308
    rows=[]
    for panel,(sizes,count) in PANELS.items():
        for bits in sizes:
            for j in range(count):
                ident=f"{panel}-{bits}-{j}"
                a=shake_256(("early-factorial-v1/"+ident).encode()).digest((bits+7)//8)
                n=(1<<(bits-1))|(int.from_bytes(a,"big")% (1<<(bits-1)))
                h=f"{n:x}"
                assert h not in seen
                seen.add(h);rows.append(dict(id=ident,panel=panel,bits=bits,n_hex=h))
    return rows
def main(action):
    rows=draw()
    pins=dict(prior=2308,source=digest(HERE/"cross_inputs.py"),protocol=digest(HERE/"cross_protocol.md"),
         yz=digest(HERE/"cover_holdout_population.json"),
         inputs={p:sha256("".join(r["n_hex"]+"\n" for r in rows if r["panel"]==p).encode()).hexdigest() for p in PANELS})
    p=HERE/"cross_population.json"
    if action=="freeze":freeze(p,pins);return
    assert action=="label" and json.loads(p.read_text())==pins
    pari=Pari(PARI_LIB)
    try:
        for row in rows:
            n=int(row["n_hex"],16);f=sorted(pari.factors(n))
            assert len(f)==len({q for q,e in f}) and all(q in pari.proved and e>0 for q,e in f) and math.prod(q**e for q,e in f)==n
            row.update(factors=",".join(f"{q:x}^{e}" for q,e in f),max_exponent=math.gcd(*(e for q,e in f)))
        save_rows(HERE/"cross_inputs.tsv.gz",rows);print(len(rows),"proved",len(pari.proved))
    finally:pari.lib.pari_close()
if __name__=="__main__":main(sys.argv[1])
