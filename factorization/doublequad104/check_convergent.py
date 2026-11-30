"""Check compact CF coverage against directly reconstructed projective columns."""
import argparse
import csv
import io
import subprocess
from collections import defaultdict
from math import gcd, isqrt
from pathlib import Path
from statistics import median


def rows(text):
    return list(csv.DictReader(io.StringIO(text), delimiter="\t"))


def direct(n, p, q, limit):
    """Use explicit large coordinates and solve two linear equations for the companion."""
    base = isqrt(4*n)
    xprev, x, yprev, y = 0, 1, 1, 0
    offset, den, digit = 0, 1, base
    first = smaller = norm = first_offset = 0
    for index in range(1, limit+1):
        xprev, x = x, digit*x+xprev
        yprev, y = y, digit*y+yprev
        a = x*x-4*n*y*y
        offset = digit*den-offset
        den, rem = divmod(4*n-offset*offset, den)
        assert rem == 0 and den > 0
        digit = (base+offset)//den
        if a > 0 and isqrt(a)**2 == a:
            continue
        for det in (-1,1):
            u, ru = divmod((p+q)*x+4*n*y*det, a)
            v, rv = divmod((p+q)*y+x*det, a)
            if ru or rv:
                continue
            assert x*v-y*u == det
            s, c = x*u-4*n*y*v, u*u-4*n*v*v
            assert s == p+q and a*c == (p-q)**2
            assert c < 0 or isqrt(c)**2 != c
            assert {gcd(n, s-abs(q-p)), gcd(n, s+abs(q-p))} == {p,q}
            if first == 0:
                first, norm = index, a
                first_offset = abs(x*xprev-4*n*y*yprev)
            if smaller == 0 and abs(a) <= q-p:
                smaller = index
    return first, norm, first_offset, smaller


def controls(binary):
    primes = [p for p in range(3,130,2) if all(p%k for k in range(2,isqrt(p)+1))]
    pairs = [(p,q) for p in primes for q in primes if p < q <= 4*p]
    # The more unbalanced N=87 illustration in the class study falls outside this theorem.
    header = "seed\tid\tbits\tn_hex\tp_hex\tq_hex\n"
    manifest = header+"".join(f"0\t{i}\t{(p*q).bit_length()}\t{p*q:x}\t{p:x}\t{q:x}\n"
                             for i,(p,q) in enumerate(pairs))
    limit = 60
    proc = subprocess.run([binary, "--steps", str(limit)], input=manifest, text=True,
                          check=True, capture_output=True)
    actual = rows(proc.stdout)
    assert len(actual) == len(pairs)
    positive = negative = completed = misses = 0
    for (p,q), r in zip(pairs, actual, strict=True):
        assert int(r["n_hex"],16) == p*q
        got = tuple(int(r[k]) for k in ("first_index","norm","offset","first_smaller_index"))
        assert got == direct(p*q,p,q,limit), (p,q,got)
        positive += got[1] > 0
        negative += got[1] < 0
        misses += got[0] == 0
        completed += int(r["period_within_limit"]) != 0
    assert min(positive, negative, completed, misses) > 0
    print("direct controls", len(pairs), "positive", positive, "negative", negative,
          "misses", misses, "periods completed", completed)


def fibonacci_pair(index):
    if index == 0:
        return 0,1
    a,b = fibonacci_pair(index//2)
    even,odd = a*(2*b-a),a*a+b*b
    return (odd,even+odd) if index % 2 else (even,odd)


def panel(binary):
    here = Path(__file__).resolve().parent
    selected = {int(r["n"]) for r in rows((here/"projective-counts.tsv").read_text())}
    source = (here.parent/"rust104"/"replication_inputs.tsv").read_text()
    lines = source.splitlines()
    original = [line for line in lines[1:] if int(line.split("\t")[3],16) in selected]
    assert len(original) == len(selected) == 24
    result = subprocess.run([binary],input="\n".join([lines[0],*original])+"\n",
                            text=True,check=True,capture_output=True)
    assert result.stdout == (here/"convergent-original.tsv").read_text()
    data = rows((here/"convergent-counts.tsv").read_text())
    observed = defaultdict(list)
    for r in rows((here.parent/"reference104"/"replication-cases.tsv").read_text()):
        if r["engine"] == "classic":
            observed[r["n_hex"]].append(int(r["wall_ns"]))
    assert len(data) == len(observed) == 132
    assert {r["n_hex"] for r in data} == set(observed)
    assert all(len(times) == 6 for times in observed.values())
    costs = {n:median(times) for n,times in observed.items()}
    for limit in (1,16,256,4096,65536,1048576):
        hits = {r["n_hex"] for r in data if 0 < int(r["first_index"]) <= limit}
        miss_cost = sum(cost for n,cost in costs.items() if n not in hits)
        print("index", limit, "hits", len(hits), "free-stage ceiling", sum(costs.values())/miss_cost)
    bound = fibonacci_pair(1048577)[0]
    assert 10**219139 <= bound < 10**219140
    print("F(1048577) has 219140 decimal digits and", bound.bit_length(), "bits")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    binary = parser.parse_args().binary.resolve()
    controls(binary)
    panel(binary)
