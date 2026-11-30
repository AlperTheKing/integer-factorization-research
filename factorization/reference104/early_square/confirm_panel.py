"""Generate and independently certify the confirmation products defined in confirm_protocol.md."""
import json
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from mainline_moment.panel import Cert, PARI, draw_candidate_prime, encode, rows
from wider_sign.study import sha

WIDTHS=(198,202,206)
SEEDS=(1489103,1489171)
PER_STRATUM=3


def main():
    target=HERE/"confirm_inputs.tsv"
    recorded=set()
    prior_primes=set()
    prior_files={}
    for path in sorted(HERE.parents[1].rglob("*.tsv*")):
        if path==target or not any(k in path.name for k in ("inputs","screened","corpus","fixture")):
            continue
        count=0
        for row in rows(path):
            h=row.get("n_hex")
            if h and int(h,16).bit_length() in WIDTHS:
                recorded.add(int(h,16))
                for key in ("p_hex","q_hex"):
                    if row.get(key):
                        prior_primes.add(int(row[key],16))
                count+=1
        if count:
            prior_files[str(path.relative_to(HERE.parents[1]))]=sha(path)
    prior_count=len(recorded)
    seen=set(prior_primes)
    generated=[]
    cert=Cert(PARI)
    try:
        for seed in SEEDS:
            for bits in WIDTHS:
                for group,count in (("balanced",PER_STRATUM),("warm",1)):
                    rng=random.Random(f"early-square-confirm/{seed}/{bits}/{group}")
                    for index in range(count):
                        while True:
                            p,q=sorted(draw_candidate_prime(bits//2,rng) for _ in range(2))
                            n=p*q
                            if p<q and n.bit_length()==bits and n not in recorded and not {p,q}&seen:
                                break
                        assert cert.prime(p) and cert.prime(q)
                        recorded.add(n)
                        seen.update((p,q))
                        generated.append(dict(seed=seed,bits=bits,group=group,index=index,
                                              n_hex=f"{n:x}",p_hex=f"{p:x}",q_hex=f"{q:x}"))
    finally:
        cert.close()
    assert len(generated)==24 and len(seen-prior_primes)==48
    data=encode(list(generated[0]),generated,False)
    if target.exists() and target.read_bytes()!=data:
        raise ValueError("confirmation inputs differ from existing selection")
    target.write_bytes(data)
    record=dict(inputs=sha(target),generator=sha(Path(__file__)),protocol=sha(HERE/"confirm_protocol.md"),
                pari=sha(PARI),measured_inputs=18,warm_inputs=6,distinct_proven_factors=48,
                excluded_moduli_at_widths=prior_count,excluded_known_prime_labels=len(prior_primes),
                prior_manifests_with_labels_at_widths=prior_files)
    (HERE/"confirm_panel-check.json").write_text(json.dumps(record,indent=2)+"\n")
    print("Certified 48 fresh labels for 18 formal and six warm-up products.")


if __name__=="__main__":
    main()
