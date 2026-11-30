"""Generate and independently check the prespecified dispatch populations."""
import argparse
from collections import Counter
from hashlib import sha256
import math
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "power_sequence"
sys.path.insert(0, str(STUDY))
from broad_panels import make_case
from panels import Pari, PARI_LIB, PREVIOUS, SMALL_PRIMES, prime_in, read_rows, save_rows
from study import freeze

SEEDS = {"i": 3401917, "j": 3402143}
FAMILIES = ("large-base", "above28", "uniform", "squarefree", "mixed-small",
            "inverse-small", "composite-multiplier", "rough-uniform")
SMALL_BITS = (10, 12, 13, 14)
LARGE_BITS = (31, 32, 32, 33)
MULT_BITS = (21, 23, 25, 27)
ROUGH_BITS = (188, 191, 192, 196)
PRIMORIAL97 = math.prod(p for p in SMALL_PRIMES if p <= 97)
HISTORY = (
    *(PREVIOUS / f"{n}_inputs.tsv.gz" for n in ("first", "repeat", "route1", "route2", "witness1", "witness2")),
    *(STUDY / f"{n}_inputs.tsv.gz" for n in "abcdefgh"),
)


def hashes(paths):
    return {str(p.relative_to(HERE.parent)): sha256(p.read_bytes()).hexdigest() for p in paths}


def design():
    sources = (HERE / "protocol.md", Path(__file__).resolve(), STUDY / "broad_panels.py",
               STUDY / "panels.py", PREVIOUS / "panel.py", PREVIOUS / "residue_panel.py",
               HERE.parent / "allrelations104/trace_check_atoms.py",
               HERE.parent / "smooth_adaptive/study.py")
    return dict(seeds=SEEDS, families=FAMILIES, prior_count=1668, formal_per_cell=2,
                warm_per_cell=1, hashes=hashes((*sources, *HISTORY)))


def history():
    seen = {int(row["n_hex"], 16) for path in HISTORY for row in read_rows(path)}
    assert len(seen) == sum(len(read_rows(path)) for path in HISTORY) == 1668
    return seen


def draw(rng, family, cell, pari):
    if family == "rough-uniform":
        width = ROUGH_BITS[cell]
        while True:
            n = rng.randrange(1 << (width - 1), 1 << width)
            if math.gcd(n, PRIMORIAL97) == 1:
                return n, dict(pari.factors(n)), 0, 0, 0
    if family not in ("mixed-small", "inverse-small"):
        return make_case(rng, family, cell, pari)
    seen = set()

    def prime(width):
        for _ in range(128):
            p = prime_in(1 << (width - 1), (1 << width) - 1, rng, pari)
            if p and p not in seen:
                seen.add(p)
                return p
        raise ArithmeticError("distinct prime generation failed")

    k = rng.randint(5, 96)
    p = prime(SMALL_BITS[cell])
    q = prime(LARGE_BITS[cell])
    singleton = ([prime(SMALL_BITS[cell]), prime(SMALL_BITS[cell])]
                 if family == "mixed-small" else [prime(MULT_BITS[cell])])
    parts = {p: k, q: k, **dict.fromkeys(singleton, 1)}
    s = math.prod(singleton)
    return s * (p * q)**k, parts, s, p * q, k


def generate(pari):
    seen = history()
    for panel, seed in SEEDS.items():
        rows = []
        for family in FAMILIES:
            for cell in range(4):
                for i in range(3):
                    rng = random.Random(f"multiplicity-dispatch-v1/{seed}/{family}/{cell}/{i}")
                    for _ in range(100):
                        avma = pari.lib.get_avma()
                        try:
                            n, parts, s, b, k = draw(rng, family, cell, pari)
                        finally:
                            pari.lib.set_avma(avma)
                        if n not in seen:
                            break
                    else:
                        raise ArithmeticError("could not obtain distinct input")
                    seen.add(n)
                    rows.append(dict(id=f"{panel}-{family}-{cell}-{i}",
                                     role="formal" if i < 2 else "warm", family=family, cell=cell,
                                     bits=n.bit_length(), n_hex=f"{n:x}", max_exponent=math.gcd(*parts.values()),
                                     s=s, b=b, k=k, factors=",".join(f"{p:x}^{e}" for p, e in sorted(parts.items()))))
        save_rows(HERE / f"{panel}_inputs.tsv.gz", rows)
        print(f"{panel} generated {len(rows)} integers", flush=True)


def check_family(family, cell, n, parts, s, b, k):
    if family in ("uniform", "rough-uniform", "squarefree"):
        assert s == b == k == 0
        if family == "squarefree":
            assert all(e == 1 for e in parts.values())
            large = [p for p in parts if p > 997]
            assert len(large) == 1 and large[0].bit_length() == 89
            target = (256, 512, 768, 1024)[cell]
            assert target <= n.bit_length() < target + 10
        else:
            width = ROUGH_BITS[cell] if family == "rough-uniform" else (192, 196, 200, 204)[cell]
            assert n.bit_length() == width
            if family == "rough-uniform":
                assert math.gcd(n, PRIMORIAL97) == 1
        return
    assert 5 <= k <= 96 and math.gcd(s, b) == 1 and n == s * b**k
    singles = [p for p in parts if parts[p] == 1]
    repeated = [p for p in parts if parts[p] == k]
    assert len(singles) + len(repeated) == len(parts) and math.prod(repeated) == b and math.prod(singles) == s
    mr = family in ("inverse-small", "mixed-small")
    assert sorted(p.bit_length() for p in repeated) == ([SMALL_BITS[cell], LARGE_BITS[cell]] if mr else [31, 33])
    widths = {
        "large-base": [MULT_BITS[cell]], "inverse-small": [MULT_BITS[cell]],
        "above28": [(29, 31, 33, 35)[cell]], "mixed-small": [SMALL_BITS[cell]] * 2,
        "composite-multiplier": [SMALL_BITS[cell]] * 2,
    }
    assert sorted(p.bit_length() for p in singles) == widths[family]


def audit(pari):
    seen, certified, count = history(), set(), {}
    newfiles = []
    for panel in SEEDS:
        path = HERE / f"{panel}_inputs.tsv.gz"
        newfiles.append(path)
        rows = read_rows(path)
        ids, gate = set(), Counter()
        all_labels = set()
        for r in rows:
            family, cell, i = r["family"], int(r["cell"]), int(r["id"].rsplit("-", 1)[1])
            assert r["id"] == f"{panel}-{family}-{cell}-{i}" and r["role"] == ("warm" if i == 2 else "formal")
            n = int(r["n_hex"], 16)
            assert n not in seen and n.bit_length() == int(r["bits"])
            seen.add(n)
            ids.add((family, cell, i))
            pairs = [tuple(t.split("^")) for t in r["factors"].split(",")]
            parts = {int(p, 16): int(e) for p, e in pairs}
            assert list(parts) == sorted(parts) and len(parts) == len(pairs)
            assert all(p >= 2 and e >= 1 for p, e in parts.items())
            assert math.prod(p**e for p, e in parts.items()) == n
            exp = math.gcd(*parts.values())
            assert int(r["max_exponent"]) == exp
            check_family(family, cell, n, parts, int(r["s"]), int(r["b"]), int(r["k"]))
            all_labels.update(parts)
            if r["role"] == "formal" and n.bit_length() >= 192 and exp == 1:
                gate[family] += 1
        assert len(rows) == len(ids) == 96
        assert ids == {(f, c, i) for f in FAMILIES for c in range(4) for i in range(3)}
        for p in all_labels - certified:
            stack = pari.lib.get_avma()
            try:
                assert pari.lib.isprime(pari.lib.strtoi(str(p).encode()))
            finally:
                pari.lib.set_avma(stack)
        certified.update(all_labels)
        count[panel] = dict(formal=64, warm=32, certified_distinct_primes=len(all_labels),
                            formal_probe_eligible=dict(gate))
    return dict(prior_inputs=1668, total_distinct_inputs=len(seen), extra_distinct_prime_labels=len(certified),
                panels=count, hashes=hashes(newfiles))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("generate", "check"))
    action = parser.parse_args().action
    freeze(HERE / "input_design.json", design())
    oracle = Pari(PARI_LIB)
    try:
        if action == "generate":
            generate(oracle)
        freeze(HERE / "input_audit.json", audit(oracle))
        print("Proved all published labels and checked each input against the specified conditions.")
    finally:
        oracle.lib.pari_close()
