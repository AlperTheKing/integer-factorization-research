"""Generate independent small composite inputs and prove both labels with PARI."""
import argparse
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from hybrid_shape_study import INPUT_FIELDS, SHAPES, WIDTHS, draw_candidate_prime, read, write
from hybrid_range_study import Cert

SEEDS = {"e": 732011, "f": 732029, "warm": 732043}


def generate(pari):
    rows = []
    seen = set()
    cert = Cert(pari)
    try:
        for panel, seed in SEEDS.items():
            for width in WIDTHS:
                for shape in SHAPES:
                    bits = width // 2 if shape == "balanced" else int(shape[1:])
                    for index in range(1 if panel == "warm" else 16):
                        rng = random.Random(f"pair-proof:{seed}:{width}:{shape}:{index}")
                        while True:
                            p, q = sorted([draw_candidate_prime(bits, rng),
                                           draw_candidate_prime(width - bits, rng)])
                            n = p * q
                            if n.bit_length() == width and p != q and n not in seen:
                                break
                        assert cert.prime(p) and cert.prime(q)
                        seen.add(n)
                        rows.append(dict(zip(INPUT_FIELDS, [panel, seed, width, shape, index,
                                                           f"{n:x}", f"{p:x}", f"{q:x}"])))
    finally:
        cert.close()
    for name in ("race-inputs.tsv", "race_join-inputs.tsv", "hybrid_shape-inputs.tsv",
                 "matched_new-inputs.tsv", "curve_cut_confirm-inputs.tsv"):
        path = HERE.parent / name
        if path.exists():
            assert all(int(row["n_hex"], 16) not in seen for row in read(path)), name
    assert len(rows) == 396
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pari", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write(args.output, INPUT_FIELDS, generate(args.pari))
