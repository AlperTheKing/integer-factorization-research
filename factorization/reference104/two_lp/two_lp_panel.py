"""Make an independent pair of balanced semiprime panels with certified labels."""
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from mainline_moment.panel import Cert, PARI, draw_candidate_prime, encode, rows

WIDTHS = (144,168,192)
SEEDS = (1392067,1392221)


def main():
    previously_seen = set()
    for path in HERE.parents[1].rglob("*.tsv*"):
        if path.parent == HERE or not any(tag in path.name for tag in ("inputs","screened","corpus")):
            continue
        for row in rows(path):
            h = row.get("n_hex")
            if h and len(h)*4 in WIDTHS:
                previously_seen.add(int(h,16))
    cert = Cert(PARI)
    cases = []
    try:
        for seed in SEEDS:
            for bits in WIDTHS:
                for group,count in (("balanced",8),("warm",1)):
                    rng = random.Random(f"exterior-graph/{seed}/{bits}/{group}")
                    for idx in range(count):
                        while True:
                            p,q = sorted(draw_candidate_prime(bits//2,rng) for _ in range(2))
                            n = p*q
                            if p<q and n.bit_length()==bits and n not in previously_seen:
                                break
                        if not (cert.prime(p) and cert.prime(q)):
                            raise ValueError("unproved factor in generated panel")
                        previously_seen.add(n)
                        cases.append(dict(seed=seed,bits=bits,group=group,index=idx,n_hex=f"{n:x}",
                                          p_hex=f"{p:x}",q_hex=f"{q:x}"))
    finally:
        cert.close()
    data = encode(list(cases[0]),cases,False)
    dest = HERE/"inputs.tsv"
    if dest.exists() and dest.read_bytes()!=data:
        raise ValueError("an existing panel differs")
    dest.write_bytes(data)
    print(f"{len(cases)} distinct semiprimes including six warmups")


if __name__ == "__main__":
    main()
