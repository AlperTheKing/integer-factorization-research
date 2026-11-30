"""Prospective quarter-moment selection on fresh balanced generated examples."""
import argparse
import ctypes
import os
from pathlib import Path
import random
from panel import Cert, HERE, PARI, draw_candidate_prime, write
from study_setup import read


def selector(path):
    f = ctypes.CDLL(str(path.resolve())).signed_native_choice
    f.argtypes = [ctypes.c_char_p]
    f.restype = ctypes.c_int
    return f


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ordinary", type=Path)
    parser.add_argument("moment", type=Path)
    parser.add_argument("out", type=Path)
    a = parser.parse_args()
    os.environ["TIFA_TUNING_DIR"] = ""
    old, new = selector(a.ordinary), selector(a.moment)
    previous = {r["n_hex"] for f in ("inputs.tsv","screened.tsv.gz") for r in read(HERE/f)}
    exact = Cert(PARI)
    rows, screen, frequency = [], [], []

    def draw(seed, width, rng, which, i):
        while True:
            p,q = sorted(draw_candidate_prime(width//2,rng) for _ in range(2))
            n = p*q
            hn = f"{n:x}"
            if p != q and n.bit_length()==width and hn not in previous and exact.prime(p) and exact.prime(q):
                break
        previous.add(hn)
        k, km = old(hn.encode()), new(hn.encode())
        assert k and km
        return dict(seed=seed,bits=width,group=which,index=i,signed_k=k,moment_k=km,n_hex=hn,p_hex=f"{p:x}",q_hex=f"{q:x}")

    try:
        for seed in (1176011,1176037):
            for bits in (132,160,192):
                u,d = (8,6) if bits<192 else (4,4)
                rng = random.Random(f"moment/disagreement/{seed}/{bits}")
                diff = sign_diff = picks = 0
                for i in range(1064):
                    r = draw(seed,bits,rng,"screened" if i>=64 else "background",i)
                    screen.append(r)
                    disagree = r["signed_k"] != r["moment_k"]
                    if i<64:
                        diff += int(disagree)
                        sign_diff += int(r["signed_k"]*r["moment_k"]<0)
                        if i<u: rows.append(dict(r,group="unconditional"))
                    elif disagree:
                        rows.append(dict(r,group="disagreement"))
                        picks += 1
                        if picks==d: break
                frequency.append(dict(seed=seed,bits=bits,background=64,different_k=diff,
                                      different_sign=sign_diff,screened=i+1-64,selected=picks))
                rows.append(draw(seed,bits,random.Random(f"moment/warm/{seed}/{bits}"),"warm",0))
    finally:
        exact.close()
    write(a.out/"moment-inputs.tsv",rows)
    write(a.out/"moment-screened.tsv.gz",screen)
    write(a.out/"moment-frequency.tsv",frequency)
    print(len(rows),"panel rows,",len(screen),"scored")


if __name__=="__main__":
    main()
