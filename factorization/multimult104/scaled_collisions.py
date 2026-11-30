"""Check five scaled MPQS roots on the two published four-multiplier panels."""
import argparse
import csv
from math import gcd
from pathlib import Path
from statistics import median

SEEDS = (105211, 105223)
SCALES = (1, 2, 3, 5, 7)
# (rank, polynomial, physical index, scale). The first two fields are one-based.
WITNESSES = {
    (105211, 1): ((1, 2, 1012, 3), (4, 4, 3354, 7)),
    (105211, 2): ((1, 4, 1628, 2), (2, 3, 2361, 1)),
    (105223, 0): ((3, 1, 2464, 3), (4, 1, 1388, 7)),
    (105223, 11): ((2, 2, 920, 3), (3, 2, 531, 7)),
}


def read_tsv(path):
    with path.open() as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def geometry(path, seed):
    cases = {}
    with path.open() as handle:
        for line in handle:
            if line.startswith("I "):
                _, actual_seed, case, bits, n_hex = line.split()
                case, n = int(case), int(n_hex,16)
                if int(actual_seed) != seed or n.bit_length() != int(bits) or case in cases:
                    raise ValueError("invalid input header")
                polys = []
                cases[case] = n, polys
            if line.startswith("P ") and len(polys) < 4:
                size, disp, a, b = map(int, line.split(maxsplit=5)[1:5])
                if size <= 0 or a <= 0:
                    raise ValueError("invalid polynomial")
                polys.append((size, disp, a, b))
    if set(cases) != set(range(33)) or any(len(v[1]) != 4 for v in cases.values()):
        raise ValueError(f"unexpected horizon in {path}")
    return cases


def position(polys, address):
    rank, number, i, c = address
    family = polys[rank-1]
    size, disp, a, b = family[number-1]
    if not 0 <= i < size or c not in SCALES:
        raise ValueError("invalid witness address")
    return c * (a*(i-disp)+b), sum(p[0] for p in family[:number-1])+i+1


def direct_witness(n, polys, addresses):
    left, left_cost = position(polys, addresses[0])
    right, right_cost = position(polys, addresses[1])
    if addresses[0][0] == addresses[1][0]:
        raise ValueError("expected two distinct families")
    minus, plus = gcd(left-right,n), gcd(left+right,n)
    if not any(1 < d < n for d in (minus,plus)):
        raise ValueError("neither sign yields a proper factor")
    return left, right, minus, plus, left_cost+right_cost


def collision(n, primes, families, scales, normalize=False):
    # The labels permit a census by residue buckets. Within each bucket any
    # representative detects whether a different signed value modulo N occurs.
    for p in primes:
        seen = {}
        for family in families:
            for size, disp, a, b in family:
                step = 1 if normalize else a
                start = (b*pow(a,-1,n) if normalize else b) - step*disp
                for i in range(size):
                    y = start + step*i
                    for c in scales:
                        value = c*y
                        r = value % p
                        if r == 0:
                            raise ValueError("nonunit row requires a separate single-row gcd check")
                        if 2*r > p:
                            value, r = -value, p-r
                        value %= n
                        old = seen.setdefault(r,value)
                        if old != value:
                            assert 1 < gcd(old-value,n) < n
                            return True
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace_dir", type=Path, help="directory containing SEED-rRANK.txt")
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).resolve().parents[1]/"results")
    parser.add_argument("--witnesses-only", action="store_true", help="verify the four gcds without the prime labels")
    args = parser.parse_args()
    hits = set()
    raw_hits = normalized_hits = positions = 0
    baseline = remaining = 0
    for seed in SEEDS:
        traces = [geometry(args.trace_dir / f"{seed}-r{r}.txt",seed) for r in range(1,5)]
        if not args.witnesses_only:
            labels = {int(r["id"]):r for r in read_tsv(args.trace_dir / f"{seed}.tsv")}
            timing_name = ("allrelations104-unrestricted-cost.tsv" if seed == SEEDS[0]
                           else "allrelations104-unrestricted-rep-cost.tsv")
            timing = {int(r["id"]):r for r in read_tsv(args.results_dir/timing_name)
                      if r["policy"]=="unrestricted" and r["method"]=="classical"}
            if set(labels) != set(range(33)) or set(timing) != set(labels):
                raise ValueError("missing labels or matched timing rows")
        for case in range(33):
            n = traces[0][case][0]
            if any(r[case][0] != n for r in traces):
                raise ValueError("mismatched moduli in ranked streams")
            families = [r[case][1] for r in traces]
            positions += sum(poly[0] for family in families for poly in family)
            key = seed,case
            if key in WITNESSES:
                left,right,minus,plus,cost = direct_witness(n,families,WITNESSES[key])
                print(f"{seed} {case}: operands {left} {right}, gcds {minus} {plus}, positions {cost}")
            if args.witnesses_only:
                continue
            row, timing_row = labels[case], timing[case]
            p,q = (int(row[k],16) for k in ("p_hex","q_hex"))
            if p*q != n or int(row["n_hex"],16)!=n or int(timing_row["n_hex"],16)!=n:
                raise ValueError("labels or timing from a different panel")
            raw_hits += collision(n,(p,q),families,(1,))
            normalized_hits += collision(n,(p,q),families,(1,),normalize=True)
            hit = collision(n,(p,q),families,SCALES)
            if hit:
                hits.add(key)
            samples = [int(v) for v in timing_row["wall_ns"].split(",")]
            if len(samples)!=6 or min(samples)<=0:
                raise ValueError("incomplete time samples")
            elapsed = median(samples)
            baseline += elapsed
            if not hit:
                remaining += elapsed
    if positions != 3_787_776:
        raise ValueError("unexpected position count")
    if not args.witnesses_only:
        if hits != set(WITNESSES) or raw_hits or normalized_hits:
            raise ValueError("census disagrees with expected discoveries or controls")
        print(f"{positions} positions, scaled {len(hits)}/66, unscaled {raw_hits}/66, normalized {normalized_hits}/66")
        print(f"Free successes, same fallback: {baseline/66000:.3f} to {remaining/66000:.3f} us, "
              f"ratio {baseline/remaining:.6f}")


if __name__ == "__main__":
    main()
