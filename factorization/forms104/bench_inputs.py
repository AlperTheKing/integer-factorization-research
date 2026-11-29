"""Independent replay of the native balanced-product generator, with input labels proved by PARI."""
import argparse
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lp104"))
from tune_inputs import passes_screen

SEEDS = (104681, 104693, 104711, 104723, 104729, 104743)
MASK = 2**64 - 1


def words(state):
    while True:
        state = (state + 0x9e3779b97f4a7c15) & MASK
        z = ((state ^ (state >> 30)) * 0xbf58476d1ce4e5b9) & MASK
        z = ((z ^ (z >> 27)) * 0x94d049bb133111eb) & MASK
        yield z ^ (z >> 31)


def draw_prime(gen, width):
    top = 1 << (width - 1)
    while True:
        n = top | 1 | (next(gen) & (top - 1))
        if passes_screen(n):
            return n


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gp", default="gp")
    args = ap.parse_args()
    rows = []
    for seed in SEEDS:
        gen = words(seed ^ 2)
        for i in range(32):
            r = next(gen)
            while r < (2**64 % 33):
                r = next(gen)
            bits = 72 + r % 33
            while True:
                p, q = sorted((draw_prime(gen,(bits+1)//2),draw_prime(gen,bits//2)))
                if (p*q).bit_length() == bits:
                    break
            if p == q:
                raise ValueError("balanced input has repeated prime")
            rows.append((seed, i, bits, p*q, p, q))
    if len({r[3] for r in rows}) != len(rows):
        raise ValueError("duplicate input")
    cert = "".join(f"print(isprime({p})*isprime({q}))\n" for *_,p,q in rows)
    result = subprocess.run([args.gp,"-qf"],input=cert,capture_output=True,text=True,check=True)
    if result.stderr or result.stdout.splitlines() != ["1"] * len(rows):
        raise ValueError("prime certificate failed")
    print("seed","id","bits","n_hex","p_hex","q_hex",sep="\t")
    for seed,i,b,n,p,q in rows:
        print(seed,i,b,f"{n:x}",f"{p:x}",f"{q:x}",sep="\t")


if __name__ == "__main__":
    main()
