"""Verify signed-square reach after ordering SIQS intervals by reduced norm."""

import argparse
from bisect import bisect_right
import csv
import gzip
from itertools import accumulate
from pathlib import Path
from random import Random

import square_tail as audit
from small_tail_gate_fresh import bounded

HERE = Path(__file__).resolve().parent
WIDTH = 250


def read_frames(panel):
    if panel == "original":
        cases, labels, _ = audit.load()
        frames = {n: (k, ps, hs) for n, (k, ps, _, hs) in cases.items() if n.bit_length() == 80}
        reference = {int(r["n_hex"], 16): (int(r["first_position"]), int(r["nullity"]))
                     for r in audit.records(HERE / "square_tail-caps.tsv")
                     if r["max_odd"] == "2" and r["bound"] == "16384"}
        return frames, labels, reference
    frames = {}
    with gzip.open(HERE / "square_tail-stage-native.txt.gz", "rt") as stream:
        for line in stream:
            tag, *fields = line.split()
            if tag == "C":
                n = int(fields[0], 16)
                halves = []
                frames[n] = int(fields[1]), tuple(map(int, fields[2:])), halves
            elif tag == "H":
                halves.append(tuple(map(int, fields)))
    labels = {int(r["n_hex"], 16): tuple(int(r[k], 16) for k in ("p_hex", "q_hex"))
              for r in audit.records(HERE / "square_tail-stage-inputs.tsv")}
    reference = {int(r["n_hex"], 16): (int(r["paid_positions"]) if r["factor_hex"] != "-" else 0,
                                        int(r["nullity"]))
                 for r in audit.records(HERE / "square_tail-stage-certificates.tsv")}
    return frames, labels, reference


def rough_cases(path, allowed):
    n = None
    rows = []
    with path.open() as source:
        for line in source:
            if line.startswith("C "):
                if n in allowed:
                    yield n, rows
                _, raw_n, _ = line.split()
                n = int(raw_n, 16)
                rows = []
            elif n in allowed:
                tag, half, pos, residual = line.split()
                assert tag == "R"
                rows.append((int(half) - 1, int(pos), int(residual, 16)))
    if n in allowed:
        yield n, rows


def identify(n, k, base, halves, rows, panel, oracle, small):
    assert len(rows) == sum(h[1] for h in halves)
    parities = audit.prime_parities(oracle, (r for _, _, r in rows))
    if panel == "original":
        allowed = {r for r, ps in parities.items() if len(ps) <= 2 and max(ps, default=0) <= 16384}
    else:
        allowed = {r for r, ps in parities.items() if bounded(r, ps, small)}
    starts = [0] + list(accumulate(h[1] for h in halves))
    eligible = []
    for i, pos, residual in rows:
        if residual not in allowed:
            continue
        sign, width, d, a, b, c = halves[i]
        assert 0 <= pos < width
        z = d * (pos if sign == 1 else -1 - pos)
        u = a * z + b
        v = a * ((a * z + 2 * b) * z + c)
        assert u * u - v == k * n
        eligible.append((starts[i] + pos, u, residual, v))
    return eligible, parities, starts


def geometry(halves, starts, n):
    chunks = []
    norms = []
    for i, (sign, width, d, a, b, c) in enumerate(halves):
        for lo in range(0, width, WIDTH):
            hi = min(width, lo + WIDTH)
            twice_pos = lo + hi - 1
            twice_z = d * (twice_pos if sign == 1 else -2 - twice_pos)
            midpoint = abs((a * twice_z + 4 * b) * twice_z + 4 * c)
            chunks.append((midpoint, i, starts[i] + lo, starts[i] + hi))
        for pos in range(width):
            z = d * (pos if sign == 1 else -1 - pos)
            norms.append(abs((a * z + 2 * b) * z + c))
    assert len(norms) == starts[-1]
    by_norm = sorted(range(len(norms)), key=norms.__getitem__)
    rand = Random(612103 ^ n)
    shuffled = chunks[:]
    rand.shuffle(shuffled)
    for name, order in (("physical", chunks), ("random", shuffled),
                        ("batch4", sorted(chunks, key=lambda q: (q[1] // 4, *q))),
                        ("midpoint", sorted(chunks))):
        rank = [0] * len(norms)
        end = [0] * len(norms)
        spans = []
        cost = 0
        for _, h, lo, hi in order:
            size = hi - lo
            rank[lo:hi] = range(cost + 1, cost + size + 1)
            end[lo:hi] = [cost + size] * size
            cost += size
            spans.append((h, lo - starts[h], hi - starts[h]))
        yield name, rank, end, spans
    rank = [0] * len(norms)
    for j, pos in enumerate(by_norm, 1):
        rank[pos] = j
    yield "exact_norm", rank, rank, []


def assess(args):
    frames, labels, reference = read_frames(args.panel)
    s = bytearray([1]) * 16385
    for p in range(2, 129):
        if s[p]:
            s[p*p::p] = bytes(len(s[p*p::p]))
    small = [p for p in range(2, len(s)) if s[p]]
    table = csv.writer(args.results, delimiter="\t", lineterminator="\n")
    table.writerow("panel n_hex policy all_positions eligible_rows nullity factor_hex positions chunk_positions "
                   "visited_halves visited_polynomials chunk_count terminal_fill terminal_physical witness_size".split())
    case_count = 0
    for n, rows in rough_cases(args.rough, frames):
        case_count += 1
        k, ps, hs = frames[n]
        eligible, parity, starts = identify(n, k, ps, hs, rows, args.panel, args.oracle, small)
        for name, rank, end, spans in geometry(hs, starts, n):
            seen = set()
            ordered = []
            for pos, u, r, v in sorted(eligible, key=lambda row: rank[row[0]]):
                if abs(u) not in seen:
                    ordered.append((pos + 1, u, r, v))
                    seen.add(abs(u))
            live = audit.peel(ordered, parity)
            witness = []
            nullity, pos1, fac, _ = audit.solve(n, ps, live, parity, labels[n], witness)
            assert nullity == reference[n][1]
            assert bool(pos1) == bool(reference[n][0])
            if name == "physical":
                assert pos1 == reference[n][0]
            pos = pos1 - 1
            visit = rank[pos] if pos1 else starts[-1]
            paid = end[pos] if pos1 else starts[-1]
            assert not fac or (max(rank[t - 1] for t, _ in witness) == visit and n % fac == 0 and 1 < fac < n)
            touched = {i for i in range(len(hs)) if min(rank[starts[i]:starts[i+1]]) <= visit}
            poly = {hs[i][2:] for i in touched}
            count = sum(rank[starts[i] + lo] <= visit for i, lo, _ in spans) if spans else 0
            table.writerow((args.panel, f"{n:x}", name, starts[-1], len(ordered), nullity,
                            f"{fac:x}" if fac else "-", visit, paid, len(touched), len(poly),
                            count, bisect_right(starts, pos) if pos1 else 0, pos1, len(witness)))
            if args.plans and name == "midpoint":
                print("C", f"{n:x}", k, visit, file=args.plans)
                for half in hs:
                    print("H", *half, file=args.plans)
                remain = visit
                for i, lo, hi in spans:
                    if remain <= 0:
                        break
                    size = min(hi-lo, remain)
                    print("S", i, lo, lo + size, file=args.plans)
                    remain -= size
                assert remain == 0
                print("E", file=args.plans)
        args.results.flush()
    assert case_count == len(frames)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("panel", choices=("original", "fresh"))
    ap.add_argument("rough", type=Path)
    ap.add_argument("oracle", type=Path)
    ap.add_argument("results", type=argparse.FileType("w"))
    ap.add_argument("--plans", type=argparse.FileType("w"))
    assess(ap.parse_args())
