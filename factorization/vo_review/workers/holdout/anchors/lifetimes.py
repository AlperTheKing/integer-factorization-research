"""Audit first-payload retention on an already verified, finite, signed event stream."""
import argparse
import csv
import hashlib
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import median

HEADER = b"family\tpoly\tpos\tx\tnegative\tlp1\tlp2\tfactors\n"
FIXED_BYTES = 16 + 1 + 2   # unsigned X, sign byte, length of factor list
ENTRY_BYTES = 8           # packed u32 exterior symbol and u32 remaining count


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


class Interval:
    __slots__ = ("first", "last", "occurrences", "exponent_bytes")

    def __init__(self, pos, exponent_bytes):
        self.first = self.last = pos
        self.occurrences = 1
        self.exponent_bytes = exponent_bytes


def visit(spans, label, pos, exponent_bytes):
    if label in spans:
        span = spans[label]
        span.last = pos
        span.occurrences += 1
    else:
        spans[label] = Interval(pos, exponent_bytes)


def peaks(spans):
    # Each partial row carries exactly one symbol: endpoint positions never clash.
    events = {}
    for s in spans.values():
        if s.first != s.last:
            events[s.first] = (1, s.exponent_bytes, False)
            events[s.last] = (-1, -s.exponent_bytes, True)
        else:
            events[s.last] = (0, 0, True)
    count = exponent = 0
    remaining = len(spans)
    # Also include cut zero, at which the complete initial frequency table exists.
    maximum = {key: (0, 0) for key in ("anchors", "exponents", "payload", "payload_and_table")}
    maximum["payload_and_table"] = (ENTRY_BYTES * remaining, 0)
    for pos, (dc, de, expires) in sorted(events.items()):
        count += dc
        exponent += de
        remaining -= int(expires)
        payload = exponent + FIXED_BYTES * count
        for key, value in (("anchors", count), ("exponents", exponent), ("payload", payload),
                           ("payload_and_table", payload + ENTRY_BYTES * remaining)):
            if value > maximum[key][0]:
                maximum[key] = value, pos
    ensure((count, exponent, remaining) == (0, 0, 0), "unterminated interval")
    return maximum


def brute_examples():
    count = 0
    # The direct definition scans the suffix for future repetitions at every cut.
    for length in range(7):
        for labels in product((0, 1, 2), repeat=length):
            spans = {}
            for i, label in enumerate(labels, 1):
                if label:
                    visit(spans, label, i, 4 * i)
            answer = peaks(spans)
            check = {k: (0, 0) for k in answer}
            for cut in range(length + 1):
                future = set(labels[cut:]) - {0}
                live = future & set(labels[:cut])
                exponent = sum(4 * (labels.index(v) + 1) for v in live)
                payload = exponent + FIXED_BYTES * len(live)
                for key, val in (("anchors", len(live)), ("exponents", exponent), ("payload", payload),
                                 ("payload_and_table", payload + ENTRY_BYTES * len(future))):
                    if val > check[key][0]:
                        check[key] = val, cut
            ensure(check == answer, ("brute cut mismatch", labels, check, answer))
            count += 1
    return count


def analyze(row, trace):
    spans, digest = {}, hashlib.sha256()
    count = partial = 0
    with trace.open("rb") as f:
        header = f.readline()
        ensure(header == HEADER, "unexpected signed trace format")
        digest.update(header)
        for count, line in enumerate(f, 1):
            digest.update(line)
            fields = line.rstrip(b"\n").split(b"\t")
            ensure(len(fields) == 8 and fields[6] == b"1", "unexpected exterior policy")
            if fields[5] == b"1":
                continue
            partial += 1
            label = int(fields[5])
            ensure(1 < label < 2**32, "label outside packed format")
            n = 0 if fields[7] == b"-" else fields[7].count(b",") + 1
            ensure(n < 2**16, "factor list outside packed format")
            visit(spans, label, count, 4 * n)
    ensure(digest.hexdigest() == row["stream_sha256"], "signed stream differs from audited endpoint")
    ensure((count, partial, len(spans)) == tuple(int(row[k]) for k in ("rows", "partial", "exterior_labels")),
           "counts differ from audited stream")
    ensure(all(s.occurrences < 2**32 for s in spans.values()), "frequency outside packed format")
    exponent = sum(s.exponent_bytes for s in spans.values())
    singleton = sum(s.occurrences == 1 for s in spans.values())
    dst = {k: row[k] for k in ("fixture", "seed", "group", "index", "bits", "k", "rows", "partial", "stream_sha256")}
    dst.update(singletons=singleton, repeated_labels=len(spans)-singleton, pairs=partial-len(spans),
               online_anchors=len(spans), online_exponent_bytes=exponent,
               online_payload_bytes=exponent+FIXED_BYTES*len(spans), initial_frequency_bytes=ENTRY_BYTES*len(spans))
    for key, (value, cut) in peaks(spans).items():
        dst["offline_" + key] = value
        dst[key + "_cut"] = cut
    return dst


def summarize(rows):
    groups = sorted({(r["group"], str(r["bits"])) for r in rows})
    for group, bits in [("balanced", "all"), ("warm", "all"), *groups]:
        items = [r for r in rows if r["group"] == group and (bits == "all" or str(r["bits"]) == bits)]
        if not items:
            continue
        def ranges(values):
            return "/".join(f"{x:.3f}" for x in (min(values), median(values), max(values)))
        def percent(num, den):
            return ranges([100 * int(r[num]) / int(r[den]) for r in items])
        def mib(col):
            return ranges([int(r[col]) / 2**20 for r in items])
        print(f"{group} {bits} ({len(items)})  min/median/max  "
              f"live/online % {percent('offline_anchors','online_anchors')}  "
              f"payload/online % {percent('offline_payload','online_payload_bytes')}  "
              f"singletons % {percent('singletons','online_anchors')}  "
              f"online payload MiB {mib('online_payload_bytes')}  "
              f"offline payload MiB {mib('offline_payload')}  "
              f"offline payload+packed frequencies MiB {mib('offline_payload_and_table')}")


def verify_replay(row, path):
    def events():
        with path.open("rb") as stream:
            next(stream)
            for line in stream:
                _, _, _, _, _, label, _, factors = line.rstrip(b"\n").split(b"\t")
                yield int(label), 0 if factors == b"-" else 4 * len(factors.split(b","))

    remaining = Counter(label for label, _ in events() if label != 1)
    live = {}
    exponents = 0
    peak = [(0, 0), (0, 0), (0, 0), (ENTRY_BYTES * len(remaining), 0)]
    for pos, (label, exponent) in enumerate(events(), 1):
        if label == 1:
            continue
        remaining[label] -= 1
        if not remaining[label]:
            exponents -= live.pop(label, 0)
            del remaining[label]
        elif label not in live:
            live[label] = exponent
            exponents += exponent
        payload = exponents + FIXED_BYTES * len(live)
        values = (len(live), exponents, payload, payload + ENTRY_BYTES * len(remaining))
        for j, value in enumerate(values):
            if value > peak[j][0]:
                peak[j] = value, pos
    keys = ("anchors", "exponents", "payload", "payload_and_table")
    ensure(not live and not remaining and
           peak == [(row["offline_" + key], row[key + "_cut"]) for key in keys], "replay mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("traces", type=Path, nargs="?")
    parser.add_argument("endpoints", type=Path, nargs="?")
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--examples-only", action="store_true")
    parser.add_argument("--summarize", type=Path, help="show distributions from an existing result TSV")
    parser.add_argument("--replay-check", action="store_true", help="also realize each peak by scanning the trace twice")
    args = parser.parse_args()
    if args.summarize:
        with args.summarize.open() as f:
            summarize(list(csv.DictReader(f, delimiter="\t")))
        return
    print(f"Verified the maxima and earliest attaining cuts by direct scans on {brute_examples()} small streams")
    if args.examples_only:
        return
    if not all([args.traces, args.endpoints, args.output]):
        parser.error("supply traces, endpoints and output")
    with args.endpoints.open() as f:
        audit = list(csv.DictReader(f, delimiter="\t"))
    ensure(len(audit) == 24 and {int(r["fixture"]) for r in audit} == set(range(24)), "incomplete panel")
    results = []
    for row in audit:
        path = args.traces / f"{int(row['fixture']):02d}-serial.tsv"
        result = analyze(row, path)
        if args.replay_check:
            verify_replay(result, path)
        results.append(result)
    with args.output.open("w") as f:
        writer = csv.DictWriter(f, results[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    print(f"Verified {sum(int(r['rows']) for r in results)} signed rows across {len(results)} fixtures")
    summarize(results)


if __name__ == "__main__":
    main()
