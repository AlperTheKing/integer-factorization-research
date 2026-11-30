"""Stationary real norm scales for the two signs at exponent 1/4."""
from math import log


def integrate(f, upper, pieces):
    step = upper / pieces
    return step/3 * (f(0) + f(upper) + sum((4 if i%2 else 2)*f(i*step) for i in range(1,pieces)))


def optimum(sign, pieces):
    # For s>1 the substitution u=1±v^4 removes the |u-1|^-1/4 singularity.
    def area(s):
        if sign < 0:
            return integrate(lambda u:(u*u+1)**(-0.25),s,pieces)
        left = integrate(lambda v:4*v*v/(2-v**4)**0.25,1,pieces)
        right = integrate(lambda v:4*v*v/(2+v**4)**0.25,(s-1)**0.25,pieces)
        return left+right

    lo, hi = 1., 8.
    for _ in range(50):
        mid=(lo+hi)/2
        if mid*(mid*mid-sign)**(-0.25) > 0.75*area(mid):
            lo=mid
        else:
            hi=mid
    s=(lo+hi)/2
    return s, 4*log(s**(-0.75)*area(s))


if __name__=="__main__":
    for count in (256,1024,4096):
        sp, pos=optimum(1,count)
        sm, neg=optimum(-1,count)
        print(f"{count} intervals: positive {sp:.10f}, negative {sm:.10f}, penalty {pos-neg:.10f}")
