"""Export exact MPQS geometry and verify it against the previous native relation census."""
import argparse
import csv
import hashlib
from itertools import zip_longest
from pathlib import Path


def table(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def groups(stream):
    current = []
    for line in stream:
        tag, *fields = line.split()
        if tag in {"I", "P", "Z"} and current:
            yield current
            current = []
        current.append((tag, fields))
    if current:
        yield current


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def strip(value, base):
    for p in base:
        if value == 1:
            break
        while value % p == 0:
            value //= p
    return value


def write_exports(native, old, manifest, evidence, geometry, checks):
    by_input = {r["n_hex"]: r for r in manifest}
    expected = {(r["n_hex"], r["method"]): r for r in evidence}
    done = set()
    geom = csv.writer(geometry, delimiter="\t", lineterminator="\n")
    cert = csv.writer(checks, delimiter="\t", lineterminator="\n")
    geom.writerow("seed id bits n_hex poly length disp a b c k pmax ordinary_count fb selected".split())
    cert.writerow(("seed id bits n_hex p_hex q_hex polys positions evaluated old_eligible "
                  "native_retained selected_outside_old_eligibility distinct_checked_positions "
                  "negative_norms geometry_sha256").split())
    for recent, prior in zip_longest(groups(native), groups(old)):
        require(recent and prior, "truncated trace")
        tag, header = recent[0]
        if tag != "Z":
            require(recent[0] == prior[0], "native and published trace headers differ")
        if tag == "I":
            seed, ident, bits, hx = header
            record = by_input[hx]
            require([record[k] for k in ("seed", "id", "bits")] == header[:3] and hx not in done,
                    "manifest/input mismatch")
            n = int(hx, 16)
            digest = hashlib.sha256()
            pol = positions = evaluated = eligible = retained = outside = checked = negatives = 0
        elif tag == "P":
            pol += 1
            length, disp, a, b, k, ev, pmax, *fb = map(int, header)
            require(recent[1][0] == "D" and recent[2][0] == "S", "missing geometry extension")
            ordinal, c, ordinary = map(int, recent[1][1])
            selected = list(map(int, recent[2][1]))
            selset = set(selected)
            require(ordinal == pol and a > 0 and a*c == b*b-k*n, "invalid exact coefficient")
            require(len(selected) == len(selset) == ev and all(0 <= i < length for i in selected),
                    "invalid native survivor list")
            require(len(set(fb)) == len(fb) and 0 < ordinary <= len(fb) and
                    all(p >= 2 for p in fb) and strip(a, fb) == 1, "invalid factor base")
            common = []
            rows = {}
            for kind, vals in prior[1:]:
                if kind == "R":
                    i, rem, flags = map(int, vals)
                    require(i not in rows and 0 <= i < length and bool(flags & 1) == (i in selset),
                            "prior R position/selection mismatch")
                    rows[i] = rem
                elif kind == "K":
                    common.append((kind, vals))
                else:
                    raise ValueError(kind)
            require(recent[3:] == common and len({vals[0] for _, vals in common}) == len(common),
                    "native retained rows differ")
            for _, (index, resid) in common:
                require(int(index) in selset and rows.get(int(index)) == int(resid),
                        "native K residual differs")
            for i in rows.keys() | selset:
                x = i-disp
                q = (a*x+2*b)*x+c
                require(q and a*q == (a*x+b)**2-k*n, "invalid signed norm")
                rem = strip(abs(q), fb)
                old_eligible = rem == 1 or pmax < rem < 1048576
                require((i in rows) == old_eligible and (not old_eligible or rows[i] == rem),
                        "direct trial division and published residual differ")
                checked += 1
                negatives += q < 0
            geometry_row = [seed, ident, bits, hx, pol, length, disp, a, b, c, k, pmax, ordinary,
                            ",".join(map(str, fb)), ",".join(map(str, selected))]
            geom.writerow(geometry_row)
            digest.update(("\t".join(map(str, geometry_row))+"\n").encode("ascii"))
            positions += length
            evaluated += ev
            eligible += len(rows)
            retained += len(common)
            outside += len(selset-rows.keys())
        elif tag == "Z":
            require(prior == [("Z", ["2"])] and header[0] == "2", "native factorization failed")
            p, q = [int(v, 16) for v in header[1:]]
            require(1 < p < q and p*q == n and
                    [p,q] == sorted(int(record[k], 16) for k in ("p_hex","q_hex")),
                    "returned factors differ from certified manifest")
            for method, count in (("retained", retained), ("all_eligible", eligible)):
                proof = expected[hx, method]
                require((pol, positions, evaluated, count) ==
                        (int(proof["polys"]), int(proof["positions"]), int(proof["budget"]),
                         int(proof["smooth"])+int(proof["partial"])), "prior ledger mismatch")
            cert.writerow([seed, ident, bits, hx, *header[1:], pol, positions, evaluated, eligible,
                           retained, outside, checked, negatives, digest.hexdigest()])
            done.add(hx)
        else:
            raise ValueError(tag)
    require(done == set(by_input), "incomplete input panel")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("native", "old", "manifest", "evidence", "geometry", "checks"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    with (args.native.open() as native, args.old.open() as old, args.geometry.open("w") as geometry,
          args.checks.open("w") as checks):
        write_exports(native, old, table(args.manifest), table(args.evidence), geometry, checks)
