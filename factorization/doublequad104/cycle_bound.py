"""Upper bounds on mixed-sign states in complete periods of sqrt(4N)."""
import argparse
import csv
import sys
from collections import defaultdict
from math import gcd, isqrt
from pathlib import Path

from gap_audit import gap_divisors


def admissible_norm(qabs, p, q):
    delta = q-p
    for a in (qabs, -qabs):
        if a > 0 and isqrt(a)**2 == a:
            continue
        c = delta**2 // a
        if gcd(a,2*(p+q),c) != 1:
            continue
        odd = a if a%2 else c
        if odd%4 != 1:
            continue
        if all(pow(odd,(prime-1)//2,prime)==1 for prime in (p,q)):
            return True
    return False


def states(p,q):
    d = 4*p*q
    floor = isqrt(d)
    total = reduced = local = 0
    candidates = set()
    for den in gap_divisors(q-p):
        total += 1
        if den > 2*floor+1:
            continue
        residues = {(p+q)%den,(-p-q)%den}
        possible_norm = admissible_norm(den,p,q)
        for residue in residues:
            offset = floor - (floor-residue)%den
            if offset < 0 or (den > offset and (den-offset)**2 >= d):
                continue
            assert 0 < d-offset**2 and (offset+den)**2>d
            assert (d-offset**2)%den == 0
            reduced += 1
            if possible_norm:
                local += 1
                candidates.add((offset,den))
    assert local == len(candidates)
    return total,reduced,local,candidates


def small():
    primes = [p for p in range(3,140,2) if all(p%k for k in range(2,isqrt(p)+1))]
    checks = hits = 0
    for i,p in enumerate(primes):
        for q in primes[i+1:]:
            if q > 4*p:
                continue
            _,_,_,possible = states(p,q)
            d,base = 4*p*q,isqrt(4*p*q)
            offset,den = 0,1
            visited = set()
            while True:
                digit = (base+offset)//den
                offset = digit*den-offset
                den = (d-offset**2)//den
                pair = offset,den
                if pair in visited:
                    break
                visited.add(pair)
                a = -den if len(visited)%2 else den
                if a>0 and isqrt(a)**2 == a:
                    continue
                if any((p+q+sign*offset)%den == 0 for sign in (-1,1)):
                    assert pair in possible
                    hits += 1
            checks += 1
    print("complete small periods",checks,"observed mixed states",hits)
    path = Path(__file__).resolve().parent.parent/"reference104"/"replication-inputs.tsv"
    with path.open() as handle:
        row, = [r for r in csv.DictReader(handle,delimiter="\t")
                if r["seed"]=="107041" and r["id"]=="40"]
    p,q = (int(row[k],16) for k in ("p_hex","q_hex"))
    r = 363365810749
    assert p*q == 341881670547776896760123 and q-p == 2*r and r%4 == 1
    assert all(r%k for k in range(3,isqrt(r)+1,2))
    assert pow(r,(p-1)//2,p)==p-1 and states(p,q)[2]==0
    print("verified global exclusion",p*q)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--small",action="store_true")
    parser.add_argument("--summary",action="store_true")
    args = parser.parse_args()
    if args.small:
        small()
        return
    here = Path(__file__).resolve().parent
    ref = here.parent/"reference104"
    if not args.summary:
        writer = csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
        writer.writerow("seed id bits n_hex divisors reduced_states locally_possible_states "
                        "max_cell_bits_sum".split())
        with (ref/"replication-inputs.tsv").open() as inp:
            for row in csv.DictReader(inp,delimiter="\t"):
                n,p,q = (int(row[k],16) for k in ("n_hex","p_hex","q_hex"))
                assert p*q==n and 2<p<q<=4*p
                total,reduced,local,possible = states(p,q)
                floor = isqrt(4*n)
                cell_bits = sum(((floor+offset)//den).bit_length() for offset,den in possible)
                writer.writerow((row["seed"],row["id"],row["bits"],row["n_hex"],total,reduced,
                                 local,cell_bits))
        return
    horizon = 1048576
    with (here/"convergent-counts.tsv").open() as inp:
        long_periods = {r["n_hex"] for r in csv.DictReader(inp,delimiter="\t")
                        if int(r["period_within_limit"]) == 0}
    with (here/"cycle-counts.tsv").open() as inp:
        records = list(csv.DictReader(inp,delimiter="\t"))
    samples = defaultdict(list)
    with (ref/"replication-cases.tsv").open() as inp:
        for r in csv.DictReader(inp,delimiter="\t"):
            if r["engine"] == "classic":
                samples[r["n_hex"]].append(int(r["wall_ns"]))
    assert len(records)==132 and {r["n_hex"] for r in records}==set(samples)==long_periods
    assert all(len(v)==6 for v in samples.values())
    weights = {n:sum(sorted(v)[2:4]) for n,v in samples.items()}
    source = (horizon+1)*sum(weights.values())

    print("weighted count numerators use denominator",horizon+1)
    for sampling, key, scale in (("uniform index","locally_possible_states",1),
                                 ("log complete-quotient cell","max_cell_bits_sum",2)):
        counts = {r["n_hex"]:scale*int(r[key]) for r in records}

        def remaining(draws):
            return sum(t*max(0,horizon+1-draws*counts[n]) for n,t in weights.items())

        print(sampling,"total",sum(counts.values()),"range",min(counts.values()),max(counts.values()))
        for draws in (1,16,256,1024):
            cost = remaining(draws)
            print("draws",draws,"ceiling",source/cost if cost else "unbounded")
        if 10*sum(weights[n] for n in counts if counts[n]==0)>sum(weights.values()):
            print("tenfold impossible with these marginal supports")
            continue
        lo,hi = 0,horizon+1
        while hi-lo>1:
            mid = (lo+hi)//2
            if 10*remaining(mid) <= source:
                hi=mid
            else:
                lo=mid
        print("first draw count at which union bound permits tenfold",hi)


if __name__ == "__main__":
    main()
