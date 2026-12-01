"""Find and verify productive prefixes in eight fixed, labelled archive streams."""
import argparse
import csv
import gzip
import json
import math
from collections import Counter, deque
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICIES = ("stock", "exact_L", "exact_4L", "equal_any", "all_square", "anchors")


def table(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as src:
        yield from csv.DictReader(src, delimiter="\t")


def powers(s):
    for term in s.split(","):
        if term != "-":
            p, _, e = term.partition("^")
            yield int(p), int(e or 1)


@dataclass(slots=True)
class Row:
    coord: tuple
    x: int
    neg: int
    base: str
    residual: int
    exterior: str
    stored: bool
    anchor: bool = False
    highbit: bool = True
    mask: int | None = None


def load(idx):
    meta = next(r for r in table(HERE / "trace/meta.tsv") if int(r["idx"]) == idx)
    base = {int(r["p"]): int(r["index"]) for r in table(HERE / "trace/bases.tsv.gz") if int(r["idx"]) == idx}
    rows = {}
    previous = (-1, -1)
    for r in table(HERE / f"decompose/factors-{idx}.tsv.gz"):
        coord = int(r["ordinal"]), int(r["pos"])
        assert coord > previous
        previous = coord
        rows[coord] = Row(coord, int(r["x"]), int(r["negative"]), r["base"],
                          int(r["residual"]), r["exterior"], bool(int(r["stored"])))
    assert len(rows) == int(meta["cands"])
    for r in table(HERE / f"anchors/extra-{idx}.tsv.gz"):
        coord = int(r["ordinal"]), int(r["pos"])
        ell = int(r["ell"])
        row = rows.get(coord)
        if row:
            assert not row.stored and int(r["selected"]) and row.residual == ell
            assert (row.x, row.neg) == (int(r["x"]), int(r["sign"]))
            assert dict(powers(row.base)) == dict(powers(r["factors"]))
            row.anchor = True
        else:
            assert not int(r["selected"])
            rows[coord] = Row(coord, int(r["x"]), int(r["sign"]), r["factors"],
                              ell, str(ell), False, True, False)
    k, n = int(meta["k"]), int(meta["n"])
    for row in rows.values():
        norm = row.x * row.x - k*n
        assert (norm < 0) == row.neg
        assert abs(norm) == row.residual * math.prod(p**e for p,e in powers(row.base))
        assert row.residual == math.prod(p**e for p,e in powers(row.exterior))
        assert math.gcd(row.x, n) == 1
    return meta, base, sorted(rows.values(), key=lambda row: row.coord)


def exterior_labels(row, policy, limit):
    if policy in ("stock", "anchors"):
        if not (row.stored or policy == "anchors" and row.anchor):
            return None
    elif not row.highbit:
        return None
    elif policy == "exact_L" and row.residual > limit:
        return None
    elif policy == "exact_4L" and row.residual > 4*limit:
        return None
    if policy == "all_square":
        return tuple(p for p,e in powers(row.exterior) if e % 2)
    return (row.residual,) if row.residual > 1 else ()


def core(rows, policy, limit):
    """Delete singleton exterior columns, retaining the original stream indices."""
    labels = [exterior_labels(row, policy, limit) for row in rows]
    counts, incidence = Counter(), {}
    for i, primes in enumerate(labels):
        for p in primes or ():
            counts[p] += 1
            incidence[p] = incidence.get(p, 0) ^ i
    queue = deque(p for p, count in counts.items() if count == 1)
    admitted = sum(ps is not None for ps in labels)
    while queue:
        p = queue.popleft()
        if counts[p] != 1:
            continue
        idx = incidence[p]
        assert labels[idx] is not None
        for q in labels[idx]:
            counts[q] -= 1
            incidence[q] ^= idx
            if counts[q] == 1:
                queue.append(q)
        labels[idx] = None
    return admitted, [(rows[i], ps) for i, ps in enumerate(labels) if ps is not None]


def evaluate_witness(bits, active, n):
    x = 1
    negatives = 0
    factors = Counter()
    coords = []
    while bits:
        low = bits & -bits
        bits ^= low
        row = active[low.bit_length() - 1][0]
        x = x * row.x % n
        negatives += row.neg
        coords.append(row.coord)
        for p,e in powers(row.base):
            factors[p] += e
        for p,e in powers(row.exterior):
            factors[p] += e
    assert not negatives % 2
    y = 1
    for p,e in factors.items():
        assert not e % 2
        y = y * pow(p, e//2, n) % n
    assert x*x % n == y*y % n
    g, h = math.gcd(x-y,n), math.gcd(x+y,n)
    assert g*h == n
    if min(g,h) == 1:
        return None
    return {"x":x, "y":y, "minus_gcd":g, "plus_gcd":h, "coordinates":coords}


def analyze(meta, base, rows, policy):
    n = int(meta["n"])
    admitted, active = core(rows, policy, int(meta["l1"]))
    columns = {p:len(base)+i for i,p in enumerate(sorted({p for _,ps in active for p in ps}))}
    pivots, history = {}, {}
    nullity, tested = 0,0
    witness = None
    for i,(row, ext) in enumerate(active):
        if row.mask is None:
            row.mask = row.neg
            for p,e in powers(row.base):
                if e % 2:
                    row.mask |= 1 << base[p]
        v = row.mask
        for p in ext:
            v |= 1 << columns[p]
        want_witness = witness is None
        subset = 1 << i if want_witness else 0
        while v:
            j = v.bit_length() - 1
            prev = pivots.get(j)
            if prev is None:
                pivots[j] = v
                if want_witness:
                    history[j] = subset
                break
            v ^= prev
            if want_witness:
                subset ^= history[j]
        else:
            nullity += 1
            if want_witness:
                tested += 1
                witness = evaluate_witness(subset, active, n)
                if witness:
                    assert int(meta["divisor"]) in (witness["minus_gcd"],witness["plus_gcd"])
                    assert witness["coordinates"][-1] == row.coord
                    history.clear()
    assert len(pivots)+nullity == len(active) and witness is not None
    ordinal,pos = witness["coordinates"][-1]
    result = dict(idx=int(meta["idx"]), policy=policy, admitted=admitted, retained=len(active),
                  nullity=nullity, tested=tested, first_polys=ordinal+1, pos=pos,
                  witness_rows=len(witness["coordinates"]), total_polys=int(meta["polys"]))
    return result,witness


def main():
    cli = argparse.ArgumentParser(__doc__)
    cli.add_argument("ids", nargs="*", type=int, choices=range(8))
    args = cli.parse_args()
    out = HERE / "prefix_results"
    out.mkdir(exist_ok=True)
    for idx in args.ids or range(8):
        meta,base,rows = load(idx)
        results, witnesses = [], {}
        for mode in POLICIES:
            r,w = analyze(meta,base,rows,mode)
            results.append(r)
            witnesses[mode] = w
        assert results[0]["first_polys"] <= int(meta["polys"])
        with open(out / f"rank-{idx}.tsv","w") as f:
            wr = csv.DictWriter(f, list(results[0]), delimiter="\t", lineterminator="\n")
            wr.writeheader()
            wr.writerows(results)
        with open(out / f"witness-{idx}.json.gz","wb") as f, gzip.GzipFile(filename="",fileobj=f,mode="wb",mtime=0) as z:
            z.write(json.dumps(witnesses, separators=(",",":")).encode())
        print(idx, [r["first_polys"] for r in results], flush=True)


if __name__ == "__main__":
    main()
