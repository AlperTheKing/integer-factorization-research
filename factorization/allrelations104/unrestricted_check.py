"""Reconstruct every unrestricted cofactor and check sampled prime exponents with PARI."""
import argparse
from collections import Counter
from math import gcd, prod
from pathlib import Path
from trace_check_atoms import Pari


def verify(plan, trace, pari):
    counts = Counter()
    for line in plan:
        tag, *v = line.split()
        if tag == "T":
            work = int(v[0])
            continue
        if next(trace, "") != line:
            raise ValueError("missing, displaced or altered geometry record")
        if tag == "I":
            n = int(v[3], 16)
            poly = 0
            bits = int(v[2])
            counts["inputs"] += 1
        elif tag == "P":
            poly += 1
            length, disp, a, b, k, _, _, *fb = map(int, v)
            base = set(fb)
            base_product = prod(base)
            tested = {0, work-1, work//2-1, work//2}
            tested.update((n+4051*poly+1543*j) % work for j in range(4))
            if bits in (72,104) and poly == 1:
                tested = range(work)
            counts["polynomials"] += 1
            for i in range(work):
                record, j, *fields = next(trace).split()
                if record != "U" or int(j) != i or len(fields)%2:
                    raise ValueError("missing row or exponent")
                terms = list(zip(map(int,fields[::2]),map(int,fields[1::2])))
                if (any(p in base or p<2 or e<1 for p,e in terms) or
                        any(t[0]>=u[0] for t,u in zip(terms,terms[1:]))):
                    raise ValueError("noncanonical residual atom")
                q, remainder = divmod((a*(i-disp)+b)**2-k*n,a)
                if remainder or not q:
                    raise ValueError("invalid polynomial value")
                cofactor = prod(p**e for p,e in terms)
                small, remainder = divmod(abs(q),cofactor)
                if remainder:
                    raise ValueError("residual product does not divide norm")
                bound = base_product
                while small > 1:
                    bound = gcd(bound,small)
                    if bound == 1:
                        raise ValueError("reported cofactor is missing a non-base prime")
                    small //= bound
                if i in tested:
                    independent = [(p,e) for p,e in pari.factors(abs(q)) if p not in base]
                    if independent != terms:
                        raise ValueError("PARI prime multiplicity disagreement")
                    counts["pari_positions"] += 1
                counts["positions"] += 1
                counts["negative_positions"] += q < 0
                counts["wider_than_word"] += cofactor.bit_length()>64
                counts["max_cofactor_bits"] = max(counts["max_cofactor_bits"],cofactor.bit_length())
    if next(trace,None) is not None:
        raise ValueError("extra trailing rows")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("libpari", "plan", "trace"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    pari = Pari(args.libpari)
    try:
        with args.plan.open() as plan, args.trace.open() as trace:
            for key,value in sorted(verify(plan,trace,pari).items()):
                print(f"{key}\t{value}")
    finally:
        pari.lib.pari_close()
