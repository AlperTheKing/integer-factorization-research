"""Check local equivalence and continuous mean log size on the archived SIQS polynomials."""
import csv
import gzip
import math
from collections import Counter
from fractions import Fraction
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRACE = HERE.parents[1] / "wide_residual" / "trace"


def read_rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as src:
        yield from csv.DictReader(src, delimiter="\t")


def factors_of_a(a, primes):
    q = a
    divisors = []
    for p in primes:
        if q % p == 0:
            q //= p
            assert q % p and p != 2
            divisors.append(p)
            if q == 1:
                break
    assert q == 1
    return divisors


def components(a, powers):
    """Precompute the CRT projectors and p-adic unit inverses for a fixed modulus."""
    m = math.prod(p**e for p,e in powers.items())
    parts = []
    for p, e in powers.items():
        pe = p**e
        unit, pv = 2*a, 1
        while unit % p == 0:
            unit //= p
            pv *= p
        z = m // pe
        projector = z * pow(z, -1, pe)
        parts.append((pe,pv,pow(unit,-1,pe),projector))
    return m, parts


def transform(b, d, m, parts):
    slope = shift = 0
    for pe,pv,inv,projector in parts:
        sign = 1 if (b-d) % pv == 0 else -1
        numerator = sign*b - d
        assert numerator % pv == 0
        local_shift = (numerator//pv)*inv % pe
        slope += sign*projector
        shift += local_shift*projector
    return slope%m, shift%m


def certify(a, b, c, d, e, m, parts):
    u,h = transform(b,d,m,parts)
    # Equality of all three coefficients in (Z/mZ)[t].
    assert math.gcd(u,m) == 1
    assert 2*a*(u*u-1) % m == 0
    assert (4*a*u*h+2*d*u-2*b) % m == 0
    assert (2*a*h*h+2*d*h+e-c) % m == 0


def direct(a,b,c,d,e,mod):
    def hist(u,v):
        return Counter(((2*a*t+2*u)*t+v) % mod for t in range(mod))
    assert hist(b,c) == hist(d,e)


def centred_log(a, disc, halfwidth):
    """Continuous mean of log|Q| at centre shift B=0. Only size differences enter the report."""
    scale = 2*a*halfwidth
    r = math.sqrt(abs(disc))/scale
    if disc > 0:
        # F(1) for F' = log|s²-r²|, with odd F.
        def xlog(z):
            return z*math.log(abs(z)) if z else 0.0
        f = xlog(1-r)+xlog(1+r)-2
    else:
        f = math.log1p(r*r)-2+2*r*math.atan(1/r)
    return math.log(2*a*halfwidth**2)+f


def shift_bound(a, disc, halfwidth, max_b):
    """Uniform bound on any within-family change in the continuous mean, as a rational."""
    scale = 2*a*halfwidth
    assert 0 <= max_b < scale
    lo,hi = (scale-max_b)**2,(scale+max_b)**2
    assert disc < lo or disc > hi  # derivative is bounded at both endpoints
    gap = min(abs(lo-disc),abs(hi-disc))
    return Fraction(max_b**2*(scale+max_b), scale*gap)


def main():
    # Opposite signs modulo 3 and 5. Exercise both positive and negative D.
    for disc in (61,-29):
        a,b,d = 15,1,11
        c,e = (b*b-disc)//30, (d*d-disc)//30
        m,parts = components(a,{3:1,5:1})
        assert transform(b,d,m,parts) == (11,8)
        for pe in (16,27,25,49,360):
            direct(a,b,c,d,e,pe)
    bases = list(read_rows(TRACE / "bases.tsv.gz"))
    summaries,certs = [],[]
    for i,r in enumerate(read_rows(TRACE / "meta.tsv")):
        assert int(r["idx"]) == i
        disc = int(r["k"])*int(r["n"])
        width = int(r["m"])
        primes = [int(row["p"]) for row in bases if int(row["idx"]) == i and int(row["p"])>1]
        summaries_for_input = []
        for fam, group in groupby(read_rows(TRACE / f"rows-{i}.tsv.gz"), key=lambda row:int(row["family"])):
            siblings = list(group)
            a = int(siblings[0]["a"])
            b,c = int(siblings[0]["b"]),int(siblings[0]["c"])
            assert math.gcd(a,disc) == 1 and a%2 and b%2
            primes_a = factors_of_a(a,primes)
            moduli = {2:4, 3:3, 5:2, 7:2}
            moduli.update({p:max(2,moduli.get(p,0)) for p in primes_a})
            m, parts = components(a, moduli)
            max_b = abs(b)
            direct_points = mixed = 0
            for j,row in enumerate(siblings):
                d,e = int(row["b"]),int(row["c"])
                assert int(row["a"]) == a and int(row["sibling"]) == j
                assert d%2 and d*d-2*a*e == disc
                if j:
                    certify(a,b,c,d,e,m,parts)
                    signs = {(1 if (b-d)%p == 0 else -1) for p in primes_a}
                    mixed += len(signs) == 2
                    if j==1:
                        for pe in (16,27,25,49,primes_a[0],primes_a[-1]):
                            direct(a,b,c,d,e,pe)
                            direct_points += pe
                max_b = max(max_b,abs(d))
            bounded = shift_bound(a,disc,width,max_b)
            summaries_for_input.append((len(siblings),mixed,direct_points,bounded,
                                        centred_log(a,disc,width),
                                        sum(math.log(p)/(p-1) for p in primes_a)))
            certs.append((i,fam,bounded))
        totals=summaries_for_input
        bound=max(row[3] for row in totals)
        norms=[row[4] for row in totals]
        penalties=[row[5] for row in totals]
        summaries.append((i,r["k"],len(totals),sum(row[0]-1 for row in totals),
                          sum(row[1] for row in totals),sum(row[2] for row in totals),
                          f"{float(bound):.12g}",f"{max(norms)-min(norms):.12g}",
                          f"{max(penalties)-min(penalties):.12g}"))
    with (HERE/"checks.tsv").open("w") as f:
        out=csv.writer(f,delimiter="\t",lineterminator="\n")
        out.writerow("idx k families sibling_comparisons mixed_signs direct_period_positions max_sibling_log_bound centred_family_log_range family_prime_penalty_range".split())
        out.writerows(summaries)
    i,fam,largest=max(certs,key=lambda row:row[2])
    assert largest < Fraction(8935,100_000_000_000)
    print("largest rational upper bound",i,fam,largest)


if __name__ == "__main__":
    main()
