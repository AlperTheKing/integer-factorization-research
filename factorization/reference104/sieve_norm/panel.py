"""Generate the balanced confirmation products and independently prove their factors."""
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mainline_moment.panel import Cert, PARI, draw_candidate_prime, encode, rows

WIDTHS = (144, 156, 168, 180, 192)
SEEDS = (1303019, 1303121)


def main():
    seen = set()
    for path in HERE.parents[1].rglob("*.tsv*"):
        if path.parent == HERE or not any(tag in path.name for tag in ("inputs", "screened", "corpus")):
            continue
        for r in rows(path):
            h = r.get("n_hex")
            if h and len(h) * 4 in WIDTHS:
                seen.add(int(h, 16))
    cert = Cert(PARI)
    panel = []
    try:
        for seed in SEEDS:
            for bits in WIDTHS:
                for group, count in (("balanced", 8), ("warm", 1)):
                    rng = random.Random(f"sieve-norm/{seed}/{bits}/{group}")
                    for i in range(count):
                        while True:
                            p, q = sorted(draw_candidate_prime(bits // 2, rng) for _ in range(2))
                            n = p * q
                            if p != q and n.bit_length() == bits and n not in seen:
                                break
                        if not (cert.prime(p) and cert.prime(q)):
                            raise ValueError("generated factor failed independent primality proof")
                        seen.add(n)
                        panel.append(dict(seed=seed, bits=bits, group=group, index=i,
                                          n_hex=f"{n:x}", p_hex=f"{p:x}", q_hex=f"{q:x}"))
    finally:
        cert.close()
    output = encode(panel[0].keys(), panel, False)
    dest = HERE / "inputs.tsv"
    if dest.exists() and dest.read_bytes() != output:
        raise ValueError("existing panel differs")
    dest.write_bytes(output)
    print(f"{len(panel)} products including ten warm-ups, both factors independently proved")


if __name__ == "__main__":
    main()
