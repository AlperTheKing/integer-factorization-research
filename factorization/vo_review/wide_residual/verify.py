"""Verify published square witnesses directly from the archived polynomials."""
import csv
import gzip
import json
from math import gcd, isqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent


def product_tree(values):
    while len(values) > 1:
        pairs = [a*b for a,b in zip(values[::2], values[1::2])]
        if len(values) % 2:
            pairs.append(values[-1])
        values = pairs
    return values[0]


def check():
    with (HERE / "inputs.tsv").open() as f:
        inputs = list(csv.DictReader(f, delimiter="\t"))
    with (HERE / "trace/meta.tsv").open() as f:
        meta = list(csv.DictReader(f, delimiter="\t"))
    verified = 0
    for idx, m in enumerate(meta):
        n,k,center = (int(m[field]) for field in ("n","k","m"))
        assert int(inputs[idx]["n"]) == n
        factors = sorted(int(inputs[idx][s]) for s in ("p","q"))
        with gzip.open(HERE / f"trace/rows-{idx}.tsv.gz", "rt") as f:
            polys = [(int(row["a"]),int(row["b"])) for row in csv.DictReader(f,delimiter="\t")]
        with gzip.open(HERE / f"prefix_results/witness-{idx}.json.gz","rt") as f:
            witnesses = json.load(f)
        with (HERE / f"prefix_results/rank-{idx}.tsv").open() as f:
            rank = list(csv.DictReader(f,delimiter="\t"))
        assert len(witnesses) == len(rank) == 6
        for policy in rank:
            w = witnesses[policy["policy"]]
            coords = [tuple(v) for v in w["coordinates"]]
            assert coords == sorted(set(coords))
            assert coords[-1] == (int(policy["first_polys"])-1, int(policy["pos"]))
            assert len(coords) == int(policy["witness_rows"])
            residues, norms = [], []
            for ordinal, pos in coords:
                a,b = polys[ordinal]
                x = abs(2*a*(pos-center)+b)
                residues.append(x)
                norms.append(x*x-k*n)
            full = product_tree(norms)
            root = isqrt(full)
            assert root*root == full
            x,y = product_tree(residues)%n,root%n
            assert (x,y) == (w["x"],w["y"])
            g,h = gcd(x-y,n), gcd(x+y,n)
            assert (g,h) == (w["minus_gcd"],w["plus_gcd"]) and sorted((g,h)) == factors
            verified += 1
    print(f"{verified} exact witnesses checked from signed integer norms and independent labels")


if __name__ == "__main__":
    check()
