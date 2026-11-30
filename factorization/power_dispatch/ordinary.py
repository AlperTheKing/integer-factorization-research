"""Freeze, independently label and measure unconditional fixed-width integers."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import sys

from inputs import HERE, HISTORY, STUDY, Pari, PARI_LIB, hashes, read_rows, save_rows
sys.path.insert(0, str(HERE))
from bench import ARMS as ALL_ARMS, ROTATIONS, measure
from study import freeze

SEEDS = {"k": 3651017, "l": 3651371}
WIDTHS = (192, 196, 200, 204)
ARMS = {m: ALL_ARMS[m] for m in ("residual", "wide", "raw_wide", "stock_residual", "pari")}
PRIOR = (*HISTORY, *(HERE / f"{p}_inputs.tsv.gz" for p in "ij"))


def draws():
    seen = {r["n_hex"] for f in PRIOR for r in read_rows(f)}
    assert len(seen) == sum(len(read_rows(f)) for f in PRIOR) == 1860
    panels = {}
    for p, seed in SEEDS.items():
        rows = []
        for cell, bits in enumerate(WIDTHS):
            for i in range(9):
                rng = random.Random(f"unconditional-integers-v1/{seed}/{bits}/{i}")
                while True:
                    n = (1 << (bits - 1)) | rng.getrandbits(bits - 1)
                    hex_n = f"{n:x}"
                    if hex_n not in seen:
                        break
                seen.add(hex_n)
                rows.append(dict(id=f"{p}-{bits}-{i}", family="uniform", cell=cell, bits=bits,
                                 role="formal" if i < 8 else "warm", n_hex=hex_n))
        panels[p] = rows
    assert len(seen) == 1932
    return panels


def raw_digest(rows):
    return sha256("".join(r["n_hex"] + "\n" for r in rows).encode()).hexdigest()


def design():
    files = [*PRIOR, HERE/"ordinary.py", HERE/"ordinary_results.py", HERE/"ordinary_protocol.md",
             HERE/"inputs.py", HERE/"bench.py", STUDY/"run.py", HERE/"pins.json",
             HERE.parent/"allrelations104"/"trace_check_atoms.py",
             HERE.parent/"smooth_adaptive"/"study.py"]
    return dict(seeds=SEEDS, widths=WIDTHS, formal_per_width=8, warm_per_width=1,
                methods=list(ARMS), scalar_cap=1, rotations=ROTATIONS, prior_excluded=1860,
                raw_panel_sha256={p: raw_digest(v) for p,v in draws().items()}, sha256=hashes(files))


def checked_design():
    expected = design()
    assert json.loads((HERE/"ordinary_design.json").read_text()) == json.loads(json.dumps(expected))


def label():
    checked_design()
    groups = draws()
    oracle = Pari(PARI_LIB)
    counts = {}
    try:
        for p, rows in groups.items():
            seen = set()
            for r in rows:
                n = int(r["n_hex"], 16)
                pairs = sorted(oracle.factors(n))
                assert len(pairs) == len({v for v,e in pairs})
                assert all(v in oracle.proved and e > 0 for v,e in pairs)
                assert math.prod(v**e for v,e in pairs) == n
                r.update(max_exponent=math.gcd(*(e for v,e in pairs)),
                         factors=",".join(f"{v:x}^{e}" for v,e in pairs), s=0, b=0, k=0)
                seen.update(v for v,e in pairs)
            save_rows(HERE/f"{p}_inputs.tsv.gz", rows)
            counts[p] = dict(inputs=len(rows), formal=sum(r["role"]=="formal" for r in rows),
                             distinct_proved_prime_labels=len(seen))
            print(p, counts[p], flush=True)
        receipt = dict(prior=1860,distinct_total_with_prior=1932,distinct_proven_primes=len(oracle.proved),
                       panels=counts, sha256=hashes([HERE/f"{p}_inputs.tsv.gz" for p in SEEDS]))
        freeze(HERE/"ordinary_input_audit.json", receipt)
    finally:
        oracle.lib.pari_close()


def manifest():
    checked_design()
    old = json.loads((HERE/"pins.json").read_text())
    for path, expected in old["sha256"].items():
        assert sha256(Path(path).read_bytes()).hexdigest() == expected, path
    files = [HERE/"ordinary_design.json", HERE/"ordinary_input_audit.json",
             *(HERE/f"{p}_inputs.tsv.gz" for p in SEEDS)]
    return dict(methods={m:[t, str(lib)] for m,(t,lib) in ARMS.items()}, caps=[1], rotations=ROTATIONS,
                sha256={**old["sha256"], **{str(f):sha256(f.read_bytes()).hexdigest() for f in files}})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("design","label","freeze",*SEEDS))
    action = parser.parse_args().action
    if action == "design":
        freeze(HERE/"ordinary_design.json",design())
    elif action == "label":
        label()
    elif action == "freeze":
        freeze(HERE/"ordinary_pins.json",manifest())
    else:
        assert json.loads((HERE/"ordinary_pins.json").read_text()) == manifest()
        measure(action, SEEDS[action], ARMS, (1,), ROTATIONS, read_rows(HERE/f"{action}_inputs.tsv.gz"),
                HERE, "ordinary-confirmation")
