"""Independent integer checks for the retrospective lattice census."""
import argparse
import csv
import io
import itertools
import math
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
PANEL = HERE / "../../reference104/matched_new-inputs.tsv"


def table(data):
    return list(csv.DictReader(io.StringIO(data), delimiter="\t"))


def dot(u, v):
    return u[0] * v[0] + u[1] * v[1]


def gauss(n, z):
    u, v = (n, 0), (z, 1)
    while True:
        if dot(u, u) > dot(v, v):
            u, v = v, u
        if 2 * abs(dot(u, v)) <= dot(u, u):
            return u, v
        k = (2 * dot(u, v) + dot(u, u)) // (2 * dot(u, u))
        v = (v[0] - k * u[0], v[1] - k * u[1])


def interval(w, shift, lo, hi):
    if w < 0:
        return interval(-w, -shift, -hi, -lo)
    assert w > 0
    return -((shift - lo) // w), (hi - shift) // w


def in_box(n, z, h):
    """Primitive (a,b), signed a and positive b; all arithmetic exact."""
    u, v = gauss(n, z)
    det = abs(u[0] * v[1] - u[1] * v[0])
    assert det == n
    bound_j = h * (abs(u[0]) + abs(u[1])) // det
    for j in range(-bound_j, bound_j + 1):
        ax, ay = j * v[0], j * v[1]
        ranges = []
        for w, shift, lo, hi in [(u[0], ax, -h, h), (u[1], ay, 1, h)]:
            if w:
                ranges.append(interval(w, shift, lo, hi))
            elif not lo <= shift <= hi:
                break
        else:
            bot = max(r[0] for r in ranges)
            top = min(r[1] for r in ranges)
            for i in range(bot, top + 1):
                a, b = i * u[0] + ax, i * u[1] + ay
                if math.gcd(a, b) == 1:
                    yield a, b


def run_rust(exe, panel, *args):
    return subprocess.run([exe, *args], input=panel, capture_output=True,
                          text=True, check=True).stdout


def check_root(row, p, q, g):
    n = p * q
    dp, dq, z, h, a, b = (int(row[k]) for k in ("order_p", "order_q", "z", "height", "a", "b"))
    assert 1 < z < n and pow(z, g, n) == 1 and g % dp == g % dq == 0
    for prime, order in [(p, dp), (q, dq)]:
        assert next(d for d in range(1, g + 1) if pow(z, d, prime) == 1) == order
    assert max(abs(a), abs(b)) == h and b > 0 and math.gcd(a, b) == 1
    assert (z * b - a) % n == 0 and math.gcd(a * b, n) == 1
    assert next(in_box(n, z, h - 1), None) is None
    return z


def check_small(exe):
    primes = [3, 5, 7, 11, 13, 17, 19, 31, 37, 43]
    panel = ["seed\tid\tbits\tn_hex\tp_hex\tq_hex"]
    pairs = list(itertools.combinations(primes, 2))
    for no, (p, q) in enumerate(pairs):
        n = p * q
        panel.append(f"0\t{no}\t{n.bit_length()}\t{n:x}\t{p:x}\t{q:x}")
    rows = table(run_rust(exe, "\n".join(panel) + "\n", "--all-orders", "--roots"))
    seen = {}
    for r in rows:
        n = int(r["n_hex"], 16)
        z, h = int(r["z"]), int(r["height"])
        # Test directly in the integer box without a reduced basis.
        found = []
        for b in range(1, h + 1):
            for a in range(-h, h + 1):
                if (a - z * b) % n == 0 and math.gcd(a, b) == 1:
                    found.append((max(abs(a), b), a, b))
        assert min(found) == (h, int(r["a"]), int(r["b"]))
        seen.setdefault(n, set()).add(z)
    for p, q in pairs:
        n = p * q
        e = n - 1
        e //= e & -e
        expected = {x for x in range(2, n) if pow(x, e, n) == 1}
        assert seen.get(n, set()) == expected
    return len(pairs), len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable")
    args = parser.parse_args()
    panel_text = PANEL.read_text()
    data = table(panel_text)
    roots = table(run_rust(args.executable, panel_text, "--all-orders", "--roots"))
    groups = {r["n_hex"]: [] for r in data}
    for r in roots:
        groups[r["n_hex"]].append(r)
    totals = [0, 0]
    for r in data:
        p, q, n = (int(r[k], 16) for k in ("p_hex", "q_hex", "n_hex"))
        assert p * q == n
        g = math.gcd(p - 1, q - 1)
        g //= g & -g
        chunk = groups[r["n_hex"]]
        values = {check_root(row, p, q, g) for row in chunk}
        assert len(values) == len(chunk) == g * g - 1
        totals[0] += len(chunk)
        totals[1] += sum(x["order_p"] == x["order_q"] for x in chunk)
    for suffix, flags in [("", []), ("_all", ["--all-orders"])]:
        expected = (HERE / f"lattice{suffix}.tsv").read_text()
        assert run_rust(args.executable, panel_text, *flags) == expected
        for r in table(expected):
            chunk = groups[r["n_hex"]]
            if not flags:
                chunk = [row for row in chunk if row["order_p"] == row["order_q"]]
            assert int(r["root_count"]) == len(chunk)
            best = min((tuple(int(row[k]) for k in ("height", "order_p", "order_q", "z", "a", "b"))
                        for row in chunk), default=None)
            if best is None:
                assert all(r[k] == "-" for k in ("min_height", "order_p", "order_q", "z", "a", "b"))
            else:
                assert tuple(int(r[k]) for k in ("min_height", "order_p", "order_q", "z", "a", "b")) == best
    small_cases, small_roots = check_small(args.executable)
    print(f"Panel of {len(data)} products: certified minima for all {totals[0]} roots, "
          f"including {totals[1]} with equal orders.")
    print(f"Independent brute enumeration on {small_cases} small products: {small_roots} roots checked.")


if __name__ == "__main__":
    main()
