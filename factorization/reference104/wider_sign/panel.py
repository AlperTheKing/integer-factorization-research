"""Generate independent, factor-certified samples and all sign-frequency denominators."""
import argparse
import ctypes
import os
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cofactor_strategy"))
from study_setup import Cert, PARI, draw_candidate_prime, write

WIDTHS = (132, 144, 160, 176, 192)
SEEDS = (1174019, 1174057)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selector", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--pari", type=Path, default=PARI)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    os.environ["TIFA_TUNING_DIR"] = ""
    choose = ctypes.CDLL(str(args.selector.resolve())).signed_native_choice
    choose.argtypes = [ctypes.c_char_p]
    choose.restype = ctypes.c_int
    certified = Cert(args.pari)
    used = set()
    inspected, panel, prevalence = [], [], []

    def draw(bits, small, rng, seed, group, i):
        while True:
            p, q = sorted((draw_candidate_prime(small, rng), draw_candidate_prime(bits-small, rng)))
            n = p*q
            if p != q and n.bit_length() == bits and n not in used and certified.prime(p) and certified.prime(q):
                break
        used.add(n)
        k = choose(f"{n:x}".encode())
        if k == 0:
            raise ValueError("selector did not accept a valid input")
        return dict(seed=seed, bits=bits, group=group, index=i, signed_k=k, n_hex=f"{n:x}",
                    p_hex=f"{p:x}", q_hex=f"{q:x}")

    try:
        for seed in SEEDS:
            for bits in WIDTHS:
                uncond, conditional, third = (12, 8, 4) if bits <= 160 else (4, 4, 2)
                bal = random.Random(f"wider-sign/balanced/{seed}/{bits}")
                picked = negative = 0
                for i in range(96 + 1500):
                    row = draw(bits, bits//2, bal, seed, "background" if i < 96 else "screened", i)
                    inspected.append(row)
                    if i < 96:
                        negative += int(row["signed_k"] < 0)
                        if i < uncond:
                            panel.append(dict(row, group="unconditional"))
                    elif row["signed_k"] < 0:
                        panel.append(dict(row, group="negative"))
                        picked += 1
                        if picked == conditional:
                            break
                prevalence.append(dict(seed=seed, bits=bits, background=96, picked_negative=negative,
                                       screened=i+1-96, selected=picked))
                for group, small, count in (("third", bits//3, third), ("warm", bits//2, 1)):
                    rng = random.Random(f"wider-sign/{group}/{seed}/{bits}")
                    for i in range(count):
                        panel.append(draw(bits, small, rng, seed, group, i))
    finally:
        certified.close()
    write(args.out / "inputs.tsv", panel)
    write(args.out / "screened.tsv.gz", inspected)
    write(args.out / "prevalence.tsv", prevalence)
    print(len(panel), "panel rows;", len(inspected), "screened, including 960 background products")


if __name__ == "__main__":
    main()
