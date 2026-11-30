"""Generate the width-and-balance panel with fresh, independently proved factors."""
import argparse
import random
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mainline_moment.panel import Cert, PARI, draw_candidate_prime, rows, encode


def history():
    excluded = set()
    for path in HERE.parents[1].rglob("*.tsv*"):
        if path.parent == HERE or not any(s in path.name for s in ("inputs", "screened", "corpus")):
            continue
        for row in rows(path):
            value = row.get("n_hex")
            if value and len(value) in (36, 42, 48):
                excluded.add(int(value, 16))
    return excluded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    tsv = HERE / "inputs.tsv"
    seen = history()
    cases = []
    cert = Cert(PARI)
    try:
        for seed in (1251031, 1251073):
            for bits in (144, 168, 192):
                for group, divisor, count in (("balanced", 2, 8), ("third", 3, 8),
                                              ("quarter", 4, 8), ("warm", 2, 1)):
                    small = bits // divisor
                    rng = random.Random(f"wide-prefix/{seed}/{bits}/{group}")
                    for index in range(count):
                        while True:
                            p, q = sorted((draw_candidate_prime(small, rng),
                                           draw_candidate_prime(bits-small, rng)))
                            n = p*q
                            if p != q and n.bit_length() == bits and n not in seen:
                                break
                        if not (cert.prime(p) and cert.prime(q)):
                            raise ValueError("Generated candidate failed proof")
                        seen.add(n)
                        cases.append(dict(seed=seed, bits=bits, group=group, index=index,
                                          n_hex=f"{n:x}", p_hex=f"{p:x}", q_hex=f"{q:x}"))
    finally:
        cert.close()
    out = encode(cases[0].keys(), cases, False)
    if args.replay or tsv.exists():
        assert tsv.read_bytes() == out
    else:
        tsv.write_bytes(out)
    print(f"{len(cases)} distinct products with both factors checked by PARI")


if __name__ == "__main__":
    main()
