"""Enumerate short cyclic groups and check trace-grid counts without timing."""
import math


def totient(n):
    return sum(math.gcd(k,n) == 1 for k in range(1,n+1))


def check():
    runs = 0
    for s in range(1, 32):
        for b in (1, 2, 4, 7):
            pairs = [(a,d) for a in range(1,b+1) for d in range(1,b+1)
                     if math.gcd(a,d)==1]
            per_pair = [0] * len(pairs)
            hit = 0
            for x in range(s):
                for y in range(s):
                    raw = (x*y == 0 or
                           any((j*x + sign*k*y) % s == 0 for j in range(1,b+1)
                               for k in range(1,b+1) for sign in (1,-1)))
                    grouped = x == 0 or y == 0
                    for i, (a,d) in enumerate(pairs):
                        h = b//max(a,d)
                        pos = s//math.gcd(a*x+d*y,s) <= h
                        neg = s//math.gcd(a*x-d*y,s) <= h
                        grouped |= pos or neg
                        per_pair[i] += pos
                    assert raw == grouped
                    hit += raw
            upper = 2*s-1
            for i, (a,d) in enumerate(pairs):
                h = b//max(a,d)
                expect = s*sum(totient(t) for t in range(1,h+1) if s%t==0)
                assert expect == per_pair[i]
                upper += 2*expect
            assert hit <= min(s*s,upper)
            if s>2*b*b and all(s%d for d in range(2,math.isqrt(s)+1)):
                assert hit == 1+(2+2*len(pairs))*(s-1)
            runs += 1
    print(f"Checked raw/grouped equality, exact signed-ray counts and union bounds for {runs} groups/grids.")


if __name__ == "__main__":
    check()
