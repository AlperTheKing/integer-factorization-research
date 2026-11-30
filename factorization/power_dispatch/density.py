"""Integer upper bounds for a bounded multiplier times a perfect power."""
from math import gcd, isqrt


def prime_degrees(limit, minimum):
    return [p for p in range(max(2, minimum), limit+1)
            if all(p % d for d in range(2,isqrt(p)+1))]


def floor_root(n, p):
    if p == 2:
        return isqrt(n)
    if n < 2:
        return n
    lo, hi = 1, 1 << ((n.bit_length()+p-1)//p)
    while hi-lo > 1:
        middle = (hi+lo)//2
        if middle**p <= n:
            lo = middle
        else:
            hi = middle
    return lo


def multiplier_blocks(bound):
    """At most 32 subintervals per dyadic scale, with inclusive integer ends."""
    first = 1
    while first <= bound:
        end = min(2*first-1, bound)
        step = max(1, first//32)
        for low in range(first, end+1, step):
            yield low, min(low+step-1, end)
        first *= 2


def upper_count(width, bound, minimum=2):
    low, high = 1 << (width-1), (1 << width)-1
    total = 0
    for a,b in multiplier_blocks(min(bound, high//4)):
        for p in prime_degrees((high//a).bit_length()-1, minimum):
            first = max(2, 1 + floor_root((low-1)//b, p))
            last = floor_root(high//a, p)
            total += (b-a+1) * max(0,last-first+1)
    return min(high-low+1,total)


def exact_power_degree(n):
    exponents = []
    d = 2
    while d*d <= n:
        v = 0
        while n%d == 0:
            v += 1
            n //= d
        if v:
            exponents.append(v)
        d += 1
    if n != 1:
        exponents.append(1)
    return gcd(*exponents)


def tiny_check():
    checks = 0
    for w in range(4,12):
        low, high = 1 << (w-1), (1 << w)-1
        for bound in (1,2,3,7,15):
            for minimum in (2,5):
                degrees = prime_degrees(w-1,minimum)
                oracle = set()
                for n in range(low, high+1):
                    for s in range(1,min(bound,n//4)+1):
                        if n%s == 0 and any(exact_power_degree(n//s)%p == 0 for p in degrees):
                            oracle.add(n)
                            break
                prime_union = {
                    s*b**p
                    for p in degrees
                    for b in range(2, floor_root(high,p)+1)
                    for s in range(1,bound+1)
                    if low <= s*b**p <= high
                }
                assert oracle == prime_union and len(oracle) <= upper_count(w,bound,minimum)
                checks += 1
    for n in range(512):
        for k in range(2,12):
            r=floor_root(n,k)
            assert r**k <= n < (r+1)**k
    return checks


def upper_decimal(num, den, digits=3):
    # Produce a decimal upper bound with integers only, including rounding.
    assert 0 < num < den
    power = 0
    scaled = num
    while scaled < den:
        scaled *= 10
        power -= 1
    unit=10**(digits-1)
    sig = (scaled*unit + den-1)//den
    if sig == 10*unit:
        sig = unit
        power += 1
    return f"{sig//unit}.{sig%unit:0{digits-1}d}e{power}"


if __name__ == "__main__":
    print("small exhaustive comparisons:",tiny_check())
    for w in (192,196,200,204):
        for minimum in (2,5):
            count = upper_count(w,(1<<28)-1,minimum)
            den = 1 << (w-1)
            bound_exp = w-1-(count-1).bit_length()
            assert count << bound_exp <= den
            print(w,minimum,count,upper_decimal(count,den),bound_exp)
