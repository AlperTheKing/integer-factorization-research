"""Freeze the new unconditioned draws before independent PARI labeling."""
import argparse
from hashlib import sha256
import json
from math import gcd, prod
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "power_dispatch"
sys.path.insert(0, str(PREVIOUS))
from ordinary import PRIOR, WIDTHS, PARI_LIB, Pari, read_rows, save_rows, freeze

SEEDS = {"m": 3991889, "n": 3992039}
PRIOR_FILES = (*PRIOR, *(PREVIOUS / f"{panel}_inputs.tsv.gz" for panel in "kl"))


def draw():
    seen = {r["n_hex"] for path in PRIOR_FILES for r in read_rows(path)}
    assert len(seen) == 1932
    rows = []
    for panel, seed in SEEDS.items():
        for width in WIDTHS:
            for i in range(8):
                rng = random.Random(f"siqs-stages-uniform-v1/{seed}/{width}/{i}")
                n = 1 << (width - 1) | rng.getrandbits(width - 1)
                encoded = f"{n:x}"
                assert encoded not in seen
                seen.add(encoded)
                rows.append(dict(id=f"{panel}-{width}-{i}", panel=panel, bits=width, n_hex=encoded))
    return rows


def design(rows):
    values = {panel: sha256("".join(r["n_hex"]+"\n" for r in rows if r["panel"] == panel).encode()).hexdigest()
              for panel in SEEDS}
    return dict(seeds=SEEDS, widths=list(WIDTHS), inputs_per_width=8, prior_count=1932,
                hex_digests=values, source_hash=sha256(Path(__file__).read_bytes()).hexdigest())


def label(rows):
    assert json.loads((HERE/"population.json").read_text()) == design(rows)
    oracle = Pari(PARI_LIB)
    try:
        for row in rows:
            n = int(row["n_hex"], 16)
            factors = sorted(oracle.factors(n))
            assert len(factors) == len({p for p, e in factors})
            assert all(p in oracle.proved and e > 0 for p, e in factors)
            assert prod(p**e for p, e in factors) == n
            row["factors"] = ",".join(f"{p:x}^{e}" for p, e in factors)
            row["max_exponent"] = gcd(*(e for p, e in factors))
        save_rows(HERE/"fresh_inputs.tsv.gz", rows)
        print(len(rows), "factorizations with", len(oracle.proved), "distinct proved primes")
    finally:
        oracle.lib.pari_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "label"))
    action = parser.parse_args().action
    rows = draw()
    if action == "freeze":
        freeze(HERE/"population.json", design(rows))
    else:
        label(rows)
