"""Certified upper bounds for fixed Fermat schedules on balanced prime pairs."""
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import lru_cache
from math import isqrt


def ceildiv(x, d):
    return -(-x // d)


@lru_cache(None)
def pi_bounds(x):
    """Dusart (2010), Theorem 6.9, (6.7), using outward logarithm bounds."""
    assert x > 2953652287
    with localcontext() as ctx:
        ctx.prec = 32
        v = Decimal(x).ln()
        lo, hi = Fraction(v.next_minus()), Fraction(v.next_plus())
    def estimate(t, c):
        return x * (1 / t + 1 / t**2 + c / t**3)
    lower = estimate(hi, 2)
    upper = estimate(lo, Fraction(2334, 1000))
    return ceildiv(lower.numerator, lower.denominator), upper.numerator // upper.denominator


def wheel_cap(h):
    # Every interval of m consecutive integers contains phi(m) units.
    cap, m, phi = h, 1, 1
    for prime in (2, 3, 5, 7, 11, 13, 17, 19, 23):
        m *= prime
        phi *= prime - 1
        whole, tail = divmod(h, m)
        cap = min(cap, whole * phi + min(tail, phi))
    return cap


def counts(lo, hi):
    if lo > hi:
        return 0, 0
    a, b = pi_bounds(lo - 1)
    c, d = pi_bounds(hi)
    return max(0, c-b), min(d-a, wheel_cap(hi-lo+1))


def image(x, multiplier, length):
    """Outward inclusive integer bounds on y with |sqrt(x)-sqrt(m*y)|<sqrt(L)."""
    assert x >= length
    radius = isqrt(4*x*length - 1)
    return ceildiv(x+length-radius, multiplier), (x+length+radius)//multiplier


def coefficient_pairs(k):
    for r in range(1, isqrt(k)+1):
        if k % r == 0:
            s = k // r
            yield r, s
            if r != s:
                yield s, r


def bounds(bits, plan, count=counts, slabs=64):
    p0, q0 = 1 << (bits//2-1), 1 << ((bits+1)//2-1)
    cutoff, qmax = 2*p0*q0, 2*q0-1
    lower, upper = 0, 0
    for j in range(slabs):
        left = p0 + p0*j//slabs
        right = p0 + p0*(j+1)//slabs - 1
        if left > right:
            continue
        pmin, pmax = count(left, right)
        lower += pmin * count(max(q0, ceildiv(cutoff, left)), qmax)[0]
        if p0 == q0:
            lower -= pmax  # safe even if only some diagonals lie in the rectangle
        qmin = max(q0, ceildiv(cutoff, right))
        if qmin > qmax:
            continue
        for k, length in plan:
            for r, s in coefficient_pairs(k):
                a = max(left, image(s*qmin, r, length)[0])
                b = min(right, image(s*qmax, r, length)[1])
                if a > b:
                    continue
                first = max(qmin, image(r*a, s, length)[0])
                last = min(qmax, image(r*b, s, length)[1])
                if first > last:
                    continue
                # At a fixed p the open real q interval has length 4*sqrt(r*p*L)/s.
                span = min(last-first+1, ceildiv(isqrt(16*r*b*length-1)+1, s))
                upper += count(a,b)[1] * min(wheel_cap(span), count(first,last)[1])
    assert lower > 0
    return upper, lower


def selfcheck():
    # Replace analytic prime counts by exact ones to check all other inequalities.
    from bisect import bisect_left, bisect_right
    for x in range(1,81):
        for length in range(1,x+1):
            for m in (1,2,3,5):
                lo,hi=image(x,m,length)
                actual=[y for y in range(1,(4*x)//m+2)
                        if x+m*y-isqrt(4*x*m*y-1)-1 < length]
                assert actual==list(range(max(lo,1),hi+1))
    prime = [p for p in range(29, 4096) if all(p % d for d in range(2,isqrt(p)+1))]
    def exact(a,b):
        n = max(0, bisect_right(prime,b)-bisect_left(prime,a))
        return n,n
    for bits in (18,19,20,21):
        p0,q0 = 1 << (bits//2-1),1 << ((bits+1)//2-1)
        for plan in ([(1,1)],[(1,16)],[(2,4),(6,9),(9,2)]):
            good,total = 0,0
            for p in prime[bisect_left(prime,p0):bisect_left(prime,2*p0)]:
                for q in prime[bisect_left(prime,q0):bisect_left(prime,2*q0)]:
                    if p==q or (p*q).bit_length()!=bits:
                        continue
                    total += 1
                    good += any(r*p+s*q-1-isqrt(4*k*p*q-1)<length
                                for k,length in plan for r,s in coefficient_pairs(k))
            num,den = bounds(bits,plan,count=exact,slabs=16)
            assert den<=total and good<=num, (bits,plan,good,total,num,den)


if __name__ == "__main__":
    selfcheck()
    schedules = {f"k1-{t}":[(1,t)] for t in (65536,1048576,16777216)}
    multipliers = (1,2,3,5,6,7,10,12,14,15,20,21,24,28,30,35)
    schedules["sixteen-4096"] = [(k,4096) for k in multipliers]
    print("bits", "plan", "upper_numerator", "lower_denominator", "upper_ppm", sep="\t")
    for bits in range(72,105):
        for name,plan in schedules.items():
            num,den=bounds(bits,plan)
            print(bits,name,num,den,min(1000000,ceildiv(num*1000000,den)),sep="\t")
