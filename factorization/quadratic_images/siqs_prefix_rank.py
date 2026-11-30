"""Reproduce the small-prime square-class ranks on a frozen, ordered SIQS trace."""
import argparse
import csv
import gzip
import hashlib
import io
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TIFA = HERE.parent / "tifa104"
sys.path.insert(0, str(TIFA))
from cofactor_study import read_trace

TRACE_SHA = "5aa58ffba49a54d8535440177a518fc1da70f2f6dc37a93d28ab78501f655654"
CUTS = (17, 31, 61)
STAGES = ("quarter", "half", "three_quarters", "pre_split", "split", "full")


def parity_labels(values):
    """Trial division completely factors these at-most-35-bit archived cofactors."""
    values = set(values)
    largest = max(values)
    assert largest.bit_length() <= 35
    limit = math.isqrt(largest)
    sieve = bytearray([1]) * (limit + 1)
    for p in range(2, math.isqrt(limit) + 1):
        if sieve[p]:
            sieve[p*p::p] = bytes((limit-p*p)//p + 1)
    primes = [p for p in range(2, limit + 1) if sieve[p]]
    labels = {}
    for value in values:
        rem = value
        odd = []
        for p in primes:
            if p*p > rem:
                break
            if rem % p == 0:
                bit = 0
                while rem % p == 0:
                    rem //= p
                    bit ^= 1
                if bit:
                    odd.append(p)
        if rem > 1:
            odd.append(rem)
        kernel = math.prod(odd)
        square, remainder = divmod(value, kernel)
        assert remainder == 0 and math.isqrt(square)**2 == square
        labels[value] = odd
    return labels


def insert(basis, value):
    while value:
        lead = value.bit_length() - 1
        if lead not in basis:
            basis[lead] = value
            break
        value ^= basis[lead]


def eliminate_nuisance(value, target, outside, inside):
    """Independently construct the supported-row space, retaining full pivot rows."""
    while value & ~target:
        lead = (value & ~target).bit_length() - 1
        if lead not in outside:
            outside[lead] = value
            return
        value ^= outside[lead]
    insert(inside, value)


def records(ctx, labels, split, factors):
    external = sorted({p for row in ctx.rows for p in labels[row.rough]})
    columns = [-1, *ctx.primes, *external]
    assert len(columns) == len(set(columns))
    index = {p: i for i,p in enumerate(columns)}
    words = []
    for row in ctx.rows:
        word = row.base_mask
        for p in labels[row.rough]:
            word ^= 1 << index[p]
        words.append(word)
    assert factors[0]*factors[1] == ctx.n and factors[0] != factors[1]
    for factor in factors:
        chars = [pow(p, (factor-1)//2, factor) for p in columns]
        assert set(chars) <= {1, factor-1}
        negative = sum(1 << i for i,x in enumerate(chars) if x != 1)
        assert all((word & negative).bit_count() % 2 == 0 for word in words)
    length = len(words)
    stages = dict(zip(STAGES, [length//4, length//2, 3*length//4, split-1, split, length]))
    for cutoff in CUTS:
        target = sum(1 << i for i,p in enumerate(columns) if 2 <= p <= cutoff)
        out = {"n_hex": f"{ctx.n:x}", "bits": ctx.n.bit_length(), "cutoff": cutoff}
        first = {level: "" for level in (1, 3, 5)}
        full, nuisance, projected, outside, inside = {}, {}, {}, {}, {}
        for i, word in enumerate(words, 1):
            insert(full, word)
            insert(nuisance, word & ~target)
            insert(projected, word & target)
            eliminate_nuisance(word, target, outside, inside)
            dimension = len(full) - len(nuisance)
            assert dimension == len(inside) <= len(projected)
            if dimension in first and first[dimension] == "":
                first[dimension] = i
            for stage, end in stages.items():
                if end == i:
                    state = (i, len(full), len(nuisance), len(projected), dimension)
                    for name, value in zip(("row", "all", "nuisance", "raw", "isolated"), state):
                        out[f"{stage}_{name}"] = value
        for level, i in first.items():
            out[f"first_rank_{level}"] = i or "NA"
        yield out


def read_tsv(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write an alternative copy of the per-input table")
    args = parser.parse_args()
    trace = HERE / "siqs_offered_trace.txt.gz"
    with gzip.open(trace, "rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == TRACE_SHA
    cases = read_trace(trace)
    labels = parity_labels(row.rough for ctx in cases for row in ctx.rows)
    refs = {int(r["n_hex"], 16): r for r in read_tsv(TIFA / "cofactor-prefix.tsv")}
    panel = {int(r["n_hex"], 16): (int(r["p_hex"], 16), int(r["q_hex"], 16))
             for r in read_tsv(TIFA / "joint_holdout-inputs.tsv")}
    assert set(refs) == set(panel) == {ctx.n for ctx in cases}
    records_out = []
    for ctx in cases:
        ref = refs[ctx.n]
        assert len(ctx.rows) == int(ref["offered"])
        records_out.extend(records(ctx, labels, int(ref["exact_first"]), panel[ctx.n]))
    data = io.StringIO()
    writer = csv.DictWriter(data, list(records_out[0]), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(records_out)
    encoded = data.getvalue().encode()
    if args.output:
        args.output.write_bytes(encoded)
    elif encoded != (HERE / "siqs_prefix_rank.tsv").read_bytes():
        raise ValueError("recomputed table differs from release")
    total = sum(len(c.rows) for c in cases)
    print(f"{len(cases)} inputs, {total} candidate rows, {len(labels)} distinct residual values, "
          f"{len(records_out)} cutoff records, SHA-256 {hashlib.sha256(encoded).hexdigest()}")


if __name__ == "__main__":
    main()
