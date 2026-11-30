"""Find compatible/incompatible projected pairs among positive triple witnesses."""
import argparse
import csv
import math
import sys

from lattice_triples import BOX, PANEL, run_rust, table, witness


def separating_powers(n, first, second):
    d1, z1 = first
    d2, z2 = second
    common = math.gcd(d1, d2)
    for k in range(1, common):
        if math.gcd(k, common) != 1:
            continue
        e1, e2 = k * (d1 // common), d2 // common
        divisor = math.gcd(pow(z1, e1, n) - pow(z2, e2, n), n)
        if 1 < divisor < n:
            return e1, e2, divisor
    return None


def find_pair(n, roots):
    seen = []
    for row in sorted(roots, key=lambda x: (int(x["height"]), int(x["z"]))):
        result = witness(n, [row], False)
        if not result:
            continue
        _, fa, fb = result
        dz = int(row["order_p"]), int(row["z"])
        assert dz[1] == math.prod(fa) * pow(math.prod(fb), -1, n) % n
        for prior, fc, fd in seen:
            separ = separating_powers(n, prior, dz)
            if separ:
                e1, e2, divisor = separ
                # Recheck from only the written small labels without rational inverses.
                a, b, c, d = (math.prod(part) for part in (fc, fd, fa, fb))
                lhs = pow(a, e1, n) * pow(d, e2, n) % n
                rhs = pow(b, e1, n) * pow(c, e2, n) % n
                assert math.gcd(lhs-rhs, n) == divisor
                return len(seen) + 1, (prior[0], dz[0], *fc, *fd, *fa, *fb, e1, e2, divisor)
        seen.append((dz, fa, fb))
    return len(seen), None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable")
    args = parser.parse_args()
    panel = PANEL.read_text()
    roots = table(run_rust(args.executable, panel, "--all-orders", "--roots"))
    by_n = {}
    for row in roots:
        if row["order_p"] == row["order_q"] and int(row["height"]) <= BOX:
            by_n.setdefault(row["n_hex"], []).append(row)
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(["seed", "id", "bits", "n_hex", "equal_roots_in_box", "ratios_found_before_stop",
                  "found", "order_first", "order_second", *[f"{x}{k}" for x in "abcd" for k in (1,2,3)],
                  "exponent_first", "exponent_second", "factor"])
    for case in table(panel):
        key = case["n_hex"]
        candidates = by_n.get(key, [])
        count, hit = find_pair(int(key, 16), candidates)
        out.writerow([case["seed"], case["id"], case["bits"], key, len(candidates),
                      count, int(bool(hit)), *(hit or ["-"] * 17)])
        sys.stdout.flush()


if __name__ == "__main__":
    main()
