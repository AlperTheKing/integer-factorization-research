"""Precommit independent Y/Z inputs; prove their labels only after the freeze."""
from datetime import datetime,timezone
from hashlib import sha256,shake_256
import json
import math
from pathlib import Path
import sys
from fresh_ordinary import HERE,STAGES,SELECT,PRIOR_FILES,PARI_LIB,Pari,read_rows,save_rows,digest

FROZEN=HERE/"cover_holdout_population.json"
OUTPUT=HERE/"cover_holdout_inputs.tsv.gz"
WIDTHS=(176,200,224,240)
PRIOR=(*PRIOR_FILES, STAGES/"fresh_inputs.tsv.gz",STAGES/"confirmation_inputs.tsv.gz",
       SELECT/"challenge_inputs.tsv.gz",HERE/"inputs.tsv.gz")

def draw():
    seen={r["n_hex"] for p in PRIOR for r in read_rows(p)}
    assert len(seen)==2260
    rows=[]
    for panel in "yz":
        for bits in WIDTHS:
            for j in range(6):
                ident=f"{panel}-{bits}-{j}"
                data=shake_256(("subsum-cover-independent-ordinary-v1/"+ident).encode()).digest((bits+7)//8)
                n=(1<<(bits-1)) | (int.from_bytes(data,"big") % (1<<(bits-1)))
                v=f"{n:x}"
                assert v not in seen
                seen.add(v)
                rows.append(dict(id=ident,panel=panel,bits=bits,n_hex=v))
    return rows

def rules(rows):
    return dict(previous_count=2260,previous_hashes={str(p):digest(p) for p in PRIOR},
                generator=digest(Path(__file__)),protocol=digest(HERE/"cover_holdout_protocol.md"),
                panels={p:sha256("".join(r["n_hex"]+"\n" for r in rows if r["panel"]==p).encode()).hexdigest() for p in "yz"})

def validate(c):
    n=int(c["n_hex"],16)
    factors=[(int(p,16),int(e)) for p,e in (v.split("^") for v in c["factors"].split(","))]
    assert n.bit_length()==int(c["bits"]) and factors==sorted(factors)
    assert len(set(p for p,e in factors))==len(factors) and all(p>1 and e>0 for p,e in factors)
    assert math.prod(p**e for p,e in factors)==n and math.gcd(*(e for p,e in factors))==int(c["max_exponent"])

def checked_rows():
    rows=draw();receipt=json.loads(FROZEN.read_text())
    assert receipt["definition"]==rules(rows) and datetime.fromisoformat(receipt["frozen_utc"]).tzinfo
    return rows

def cases():
    expected=checked_rows()
    results=read_rows(OUTPUT)
    for c,r in zip(results,expected,strict=True):
        assert all(str(c[k])==str(v) for k,v in r.items())
        validate(c)
    assert len(results)==48
    return {c["id"]:c for c in results}

def main(action):
    if action=="freeze":
        if FROZEN.exists():
            checked_rows()
        else:
            assert not OUTPUT.exists()
            record=dict(frozen_utc=datetime.now(timezone.utc).isoformat(),definition=rules(draw()))
            with FROZEN.open("x") as f:json.dump(record,f,indent=2);f.write("\n")
        return
    if action=="check":
        checked_rows();return
    assert action=="label"
    rows=checked_rows()
    if OUTPUT.exists():
        cases();return
    oracle=Pari(PARI_LIB)
    try:
        for c in rows:
            f=sorted(oracle.factors(int(c["n_hex"],16)))
            assert all(p in oracle.proved for p,e in f)
            c["factors"]=",".join(f"{p:x}^{e}" for p,e in f)
            c["max_exponent"]=math.gcd(*(e for p,e in f))
            validate(c)
        save_rows(OUTPUT,rows)
        proof=dict(count=len(cases()),distinct_proved_primes=len(oracle.proved),
                   labels_done_utc=datetime.now(timezone.utc).isoformat(),population_hash=digest(FROZEN),labels_hash=digest(OUTPUT))
        (HERE/"cover_holdout_labels.json").write_text(json.dumps(proof,indent=2)+"\n")
    finally:
        oracle.lib.pari_close()

if __name__=="__main__":main(sys.argv[1])
