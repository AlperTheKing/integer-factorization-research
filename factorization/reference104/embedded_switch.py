"""Confirm a frozen SIQS-first / embedded msiqs route on fresh balanced products."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
import random
import statistics
import subprocess
from types import SimpleNamespace

import sieve_dispatch as driver
from sieve_switch import HERE, WIDTHS, Cert, bench, table, write

SEEDS = (942731, 942743)
CUTOFF = 156
REPS = 4
CONFIG = "0 1\n156 3\n"


def new_panel(pari):
    cert = Cert(pari)
    rows = []
    def prime(rng, bits):
        while True:
            n = (1 << (bits - 1)) | rng.getrandbits(bits - 1) | 1
            if cert.prime(n):
                return n
    for bits in WIDTHS:
        for seed in SEEDS:
            for i in range(4):
                rng = random.Random(f"embedded-switch:{seed}:{bits}:{i}")
                while True:
                    p, q = sorted((prime(rng, bits // 2), prime(rng, bits // 2)))
                    n = p * q
                    if p < q and n.bit_length() == bits:
                        break
                rows.append(dict(bits=bits, seed=seed, id=i, n_hex=f"{n:x}",
                                 p_hex=f"{p:x}", q_hex=f"{q:x}"))
    cert.close()
    fresh = {int(r["n_hex"], 16) for r in rows}
    assert len(fresh) == len(rows) == 64
    for path in HERE.parent.glob("**/*inputs*.tsv"):
        if path.name == "embedded_switch-inputs.tsv":
            continue
        with path.open() as stream:
            old = csv.DictReader((s for s in stream if not s.startswith("#")), delimiter="\t")
            if old.fieldnames and "n_hex" in old.fieldnames:
                assert not any(int(r["n_hex"], 16) in fresh for r in old), path
    return rows


def schedule(rows):
    seq = []
    first = {}
    for w in WIDTHS:
        group = [r for r in rows if int(r["bits"]) == w]
        assert len(group) == 8
        for i, r in enumerate(random.Random(942751 + w).sample(group, 8)):
            first[r["n_hex"]] = i % 2
    for rep in range(REPS):
        for r in random.Random(942767 + rep).sample(rows, len(rows)):
            order = "ER" if (first[r["n_hex"]] + rep) % 2 == 0 else "RE"
            for slot, code in enumerate(order):
                seq.append((rep, slot, code, r))
    return seq


def summary(raw):
    by = defaultdict(list)
    for r in raw:
        by[int(r["bits"]), r["n_hex"], r["policy"]].append(int(r["wall_ns"]))
    assert len(by) == 128 and all(len(ts) == REPS for ts in by.values())
    med = {k: statistics.median(ts) / 1000 for k, ts in by.items()}
    out = []
    bands = [("low", [w for w in WIDTHS if w < CUTOFF]),
             ("identical_high", [w for w in WIDTHS if w >= CUTOFF]), ("all", WIDTHS)]
    for tag, widths in [(str(w), [w]) for w in WIDTHS] + bands:
        groups = [[(t, med[b, n, "R"]) for (b, n, mode), t in med.items()
                   if b == w and mode == "E"] for w in widths]
        assert all(len(g) == 8 for g in groups)
        pairs = sum(groups, [])
        e, r = map(statistics.mean, zip(*pairs))
        rng = random.Random(942779)
        boot = []
        for _ in range(4000):
            x, y = map(sum, zip(*(v for g in groups for v in rng.choices(g, k=len(g)))))
            boot.append(x / y)
        boot.sort()
        out.append(dict(bits=tag, n=len(pairs), embedded_us=round(e, 3), route_us=round(r, 3),
                        embedded_div_route=round(e/r, 6), lo95=round(boot[100], 6),
                        hi95=round(boot[3899], 6), wins=sum(x > y for x, y in pairs)))
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("phase", choices=("freeze", "measure", "summary"))
    for arg in ("resident", "pari", "out"):
        cli.add_argument(arg, type=lambda x: Path(x).resolve())
    a = cli.parse_args()
    dest = lambda suffix: a.out / ("embedded_switch-" + suffix)
    driver_pin = json.loads((HERE / "sieve_dispatch-freeze.json").read_text())
    assert bench.sha(a.resident/"resident") == driver_pin["programs"]["resident"]
    assert all(bench.sha(a.resident/(k+".dylib")) == sha for k, sha in driver_pin["libs"].items())
    src = (a.resident/"resident.c").read_text()
    assert '{"general","sieve","mainline","embedded"}' in src and "policy=='E' ? 3 : 1" in src
    assert "policy=='R' ? range_route(mpz_sizeinbase(n,2),starts,choices,used)" in src
    old = table(HERE / "sieve_switch-repeat-inputs.tsv")
    warm = [next(r for r in old if int(r["bits"]) == w) for w in (128, 192)]
    if a.phase == "freeze":
        a.out.mkdir()
        dest("route.cfg").write_text(CONFIG)
        write(dest("inputs.tsv"), new_panel(a.pari))
    meta = dict(cut=CUTOFF, seeds=SEEDS, widths=WIDTHS, repetitions=REPS, source=bench.sha(Path(__file__)),
                route=bench.sha(dest("route.cfg")), inputs=bench.sha(dest("inputs.tsv")),
                resident=driver_pin["programs"]["resident"], libraries=driver_pin["libs"],
                hs=bench.sha(a.resident/"resident.c"), helpers=bench.sha(Path(driver.__file__)),
                warm=[r["n_hex"] for r in warm],
                primary="mean complete serial time ratio fixed embedded / Rust route on all 64 products",
                secondary="low 24 and same-embedded high 40, individual widths descriptive",
                order="four per-input measurement pairs, twice ER and twice RE per product, within-width balanced")
    assert dest("route.cfg").read_text() == CONFIG and not list((a.resident/"empty").iterdir())
    if a.phase == "freeze":
        dest("freeze.json").write_text(json.dumps(meta, indent=2) + "\n")
        return
    assert json.loads(dest("freeze.json").read_text()) == json.loads(json.dumps(meta))
    if a.phase == "summary":
        with gzip.open(dest("calls.tsv.gz"), "rt") as f:
            write(dest("summary.tsv"), summary(list(csv.DictReader(f, delimiter="\t"))))
        return
    seq = [(None, i, code, row) for row in warm for i, code in enumerate("ERRE")]
    seq.extend(schedule(table(dest("inputs.tsv"))))
    data = "".join(f"{code} {row['n_hex']}\n" for _, _, code, row in seq)
    run = subprocess.run([a.resident/"resident", a.resident, "hybrid", dest("route.cfg")],
                         input=data, text=True, capture_output=True, check=True, timeout=240,
                         env=driver.env(SimpleNamespace(out=a.resident)))
    assert not run.stderr
    out = []
    for (rep, slot, code, row), line in zip(seq, run.stdout.splitlines(), strict=True):
        expected = "sieve" if code == "R" and int(row["bits"]) < CUTOFF else "embedded"
        result = driver.parse(line, row, expected)
        assert result["fallback"] == "0"
        if rep is not None:
            out.append(dict(rep=rep, slot=slot, policy=code, bits=row["bits"], **result))
    assert len(out) == 512
    write(dest("calls.tsv.gz"), out)


if __name__ == "__main__":
    main()
