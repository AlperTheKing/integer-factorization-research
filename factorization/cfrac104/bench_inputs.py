"""Build the two fixed synthetic product panels and certify their prime labels."""
import argparse
from pathlib import Path
import random
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lp104"))
from inputs import draw_candidate_prime


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gp", default="gp")
    parser.add_argument("--seed",type=int,action="append",help="one 66-product panel per distinct seed")
    args = parser.parse_args()
    seeds = args.seed or (104801, 104803)
    if len(set(seeds)) != len(seeds):
        raise ValueError("duplicate generator seed")
    rows = []
    for seed in seeds:
        rng = random.Random(seed)
        for i in range(66):
            width = 72 + i % 33
            while True:
                p = draw_candidate_prime((width + 1) // 2, rng)
                q = draw_candidate_prime(width // 2, rng)
                if p != q and (p*q).bit_length() == width:
                    rows.append((seed, i, width, p*q, min(p, q), max(p, q)))
                    break
    if len({r[3] for r in rows}) != 66*len(seeds):
        raise ValueError("duplicate product")
    script = "".join(f"print(isprime({p})*isprime({q}))\n" for *_, p, q in rows)
    run = subprocess.run([args.gp, "-qf"], input=script, text=True, capture_output=True, check=True)
    if run.stderr or run.stdout.splitlines() != ["1"]*len(rows):
        raise ValueError("failed prime verification")
    print("seed", "id", "bits", "n_hex", "p_hex", "q_hex", sep="\t")
    for seed, i, width, n, p, q in rows:
        print(seed, i, width, f"{n:x}", f"{p:x}", f"{q:x}", sep="\t")


if __name__ == "__main__":
    main()
