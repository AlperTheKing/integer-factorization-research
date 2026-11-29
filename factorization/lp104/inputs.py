"""Generate balanced, synthetic 72–104-bit benchmark inputs; certify their labels with PARI."""
import argparse
import random
import subprocess


def draw_candidate_prime(bits, rng):
    while True:
        n = (1 << (bits - 1)) | rng.getrandbits(bits - 1) | 1
        d = n - 1
        while not d & 1:
            d //= 2
        s = ((n - 1) // d).bit_length() - 1
        for base in (2, 3, 5, 7, 11, 13, 17):
            x = pow(base, d, n)
            if x in (1, n - 1):
                continue
            for _ in range(s - 1):
                x = x*x % n
                if x == n - 1:
                    break
            else:
                break
        else:
            return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gp", default="gp")
    args = parser.parse_args()
    records = []
    for seed in (104471, 104477, 104479):
        rng = random.Random(seed)
        for i in range(66):
            bits = 72 + i % 33
            while True:
                p = draw_candidate_prime((bits + 1)//2, rng)
                q = draw_candidate_prime(bits//2, rng)
                if p != q and (p*q).bit_length() == bits:
                    break
            records.append((seed, i, bits, p*q, min(p,q), max(p,q)))
    assert len({r[3] for r in records}) == len(records) == 198
    script = "".join(f"print(isprime({p})*isprime({q}))\n" for *_, p, q in records)
    run = subprocess.run([args.gp, "-qf"], input=script, capture_output=True, text=True, check=True)
    if run.stderr or run.stdout.splitlines() != ["1"]*len(records):
        raise ValueError("PARI failed to certify every factor")
    print("seed", "id", "bits", "n_hex", "p_hex", "q_hex", sep="\t")
    for seed,i,b,n,p,q in records:
        print(seed,i,b,f"{n:x}",f"{p:x}",f"{q:x}",sep="\t")


if __name__ == "__main__":
    main()
