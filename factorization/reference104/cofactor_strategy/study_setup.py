"""Create and verify the fresh, factor-certified experimental input panel."""

import csv
import gzip
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF = HERE.parent
sys.path.insert(0, str(REF))
from hybrid_shape_study import INPUT_FIELDS, SHAPES, WIDTHS, draw_candidate_prime
from hybrid_range_study import Cert

TRAIN = REF / "pairproof/inputs.tsv"
PARI = Path("/private/tmp/asal-cm-build/pari/lib/libpari.dylib")
RUNNER = Path("/private/tmp/cofactor-engine-01/runner")
GRID = Path("/private/tmp/tifa104-tune-study/trained/grid/siqs.tuning")
EMPTY = Path("/private/tmp/cofactor-study-empty-01")
LIBRARIES = {
    "A4PAIR_LIB": Path("/private/tmp/pairproof-a4-01/liba4pair.dylib"),
    "FACUL_LIB": Path("/private/tmp/cofactor-facul-01/libfaculbench.dylib"),
    "CROSS_LIB": Path("/private/tmp/cofactor-cross-01/libcross.dylib"),
    "PAIRPROOF_REFERENCES": Path("/private/tmp/parallel-ref-01"),
}
SEEDS = {"g": 914513, "h": 914527}
CADO = ("p1", "pplus27", "pplus65", "ecm12a", "ecm12b", "ecm16", "ecmsigma")
CROSS = ("cross1", "cross4", "cross12", "twin", "solo65")
PALETTES = {"cado": CADO, "cross": CROSS, "full": CADO + CROSS}
FIXED = ("sieve", "sieve2", "stock1", "stock2", "retained1", "retained2",
         "cado", "race", "switch", "flint1", "parifactor1", "msiqs1")
ARMS = {name: [name] for name in FIXED}
ARMS.update({name: ["single", name] for name in ("cross12", "twin")})
ARMS.update({name + "_plan": ["sequence", str(HERE / f"study-{name}.plan")] for name in PALETTES})
ARMS["full_race"] = ["parallel", str(HERE / "study-full.plan")]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def write(path, rows):
    import io
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    raw = buf.getvalue().encode()
    path.write_bytes(gzip.compress(raw, mtime=0) if path.suffix == ".gz" else raw)


def freeze(path, data):
    text = json.dumps(data, sort_keys=True, indent=2) + "\n"
    if path.exists() and path.read_text() != text:
        raise ValueError(f"existing freeze differs: {path}")
    if not path.exists():
        path.write_text(text)


def blind_panel():
    history = read(TRAIN)
    seen = {int(row["n_hex"], 16) for row in history}
    assert len(history) == len(seen) == 396
    assert sum(row["panel"] in {"e", "f"} for row in history) == 384
    cert = Cert(PARI)
    rows = []
    try:
        for group, seed in SEEDS.items():
            for w in WIDTHS:
                for shape in SHAPES:
                    small = w // 2 if shape == "balanced" else int(shape[1:])
                    for i in range(8):
                        rng = random.Random(f"cofactor-sequence:{seed}:{w}:{shape}:{i}")
                        while True:
                            p, q = sorted((draw_candidate_prime(small, rng), draw_candidate_prime(w-small, rng)))
                            n = p * q
                            if p != q and n.bit_length() == w and n not in seen:
                                break
                        assert cert.prime(p) and cert.prime(q)
                        rows.append(dict(zip(INPUT_FIELDS, (group, seed, w, shape, i, f"{n:x}", f"{p:x}", f"{q:x}"))))
                        seen.add(n)
    finally:
        cert.close()
    fresh = {r["n_hex"] for r in rows}
    assert len(rows) == len(fresh) == 192
    # Independent from earlier reference panels that use the same field convention.
    for archive in REF.glob("**/*inputs*.tsv"):
        if archive.parent == HERE:
            continue
        for r in read(archive):
            if r.get("n_hex", "").lower() in fresh:
                raise ValueError(f"blind input overlaps {archive}")
    destination = HERE / "study-inputs.tsv"
    write(destination, rows)
    freeze(HERE / "study-corpus-freeze.json", dict(
        seeds=SEEDS, widths=WIDTHS, shapes=SHAPES, count=192, per_stratum=8,
        stages=PALETTES, arms=ARMS, training_repeats=3, blind_repeats=4, horizon=4,
        hashes={str(p): digest(p) for p in (TRAIN, PARI, destination, HERE/"study-protocol.md",
                                            Path(__file__), REF.parent/"lp104/inputs.py")},
    ))
    print("Fresh panels certified and frozen.", flush=True)


if __name__ == "__main__":
    blind_panel()
