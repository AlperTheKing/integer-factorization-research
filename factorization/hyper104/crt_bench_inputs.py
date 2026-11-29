"""Generate a fresh equal-width panel for longer Fermat windows."""
import argparse
from math import isqrt
import random
import subprocess

from bench_inputs import draw_candidate_prime, next_candidate

SEEDS = (104951, 104959)
PANELS = ("ordinary", "close", "far")
BANDS = {
    "close": ((0, 0), (1, 255), (256, 4095), (4096, 65535)),
    "far": ((65536, 262143), (262144, 1048575), (1048576, 4194303),
            (4194304, 8388607), (8388608, 16711679), (16711680, 16777215)),
}


def sample(seed, bits, panel, seeds=SEEDS):
    rng = random.Random(f"crt104:{seed}:{bits}:{panel}")
    if panel == "ordinary":
        while True:
            p = draw_candidate_prime((bits + 1) // 2, rng)
            q = draw_candidate_prime(bits // 2, rng)
            if p != q and (p*q).bit_length() == bits:
                return min(p,q), max(p,q)
    bands = BANDS[panel]
    lo, hi = bands[(bits - 72 + 3 * seeds.index(seed)) % len(bands)]
    while True:
        p = next_candidate(isqrt(rng.randrange(1 << (bits-1), 1 << bits)))
        t = rng.randint(lo,hi)
        q = next_candidate(max(p+2, p+t+isqrt(4*p*t)))
        n = p*q
        if n.bit_length() == bits and lo <= p+q-1-isqrt(4*n-1) <= hi:
            return p, q


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gp", default="gp")
    parser.add_argument("--seeds", type=int, nargs=2, default=SEEDS)
    args = parser.parse_args()
    rows = []
    for seed in args.seeds:
        for bits in range(72,105):
            for j,panel in enumerate(PANELS):
                p,q = sample(seed,bits,panel,args.seeds)
                n = p*q
                rows.append((seed,3*(bits-72)+j,bits,n,p,q,panel,p+q-1-isqrt(4*n-1)))
    if len(set(r[3] for r in rows)) != len(rows):
        raise ValueError("duplicate product")
    script = "".join(f"print(isprime({r[4]})*isprime({r[5]}))\n" for r in rows)
    run = subprocess.run([args.gp,"-qf"],input=script,text=True,capture_output=True,check=True)
    if run.stderr or run.stdout.splitlines() != ["1"]*len(rows):
        raise ValueError("PARI factor certification failed")
    print("seed","id","bits","n_hex","p_hex","q_hex","panel","u","v","target_offset",sep="\t")
    for seed,i,b,n,p,q,panel,off in rows:
        print(seed,i,b,f"{n:x}",f"{p:x}",f"{q:x}",panel,1,1,off,sep="\t")


if __name__=="__main__":
    main()
