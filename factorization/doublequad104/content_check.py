"""Verify the shared-content bound over full primitive residue periods."""
from math import gcd


def value(form, x, y):
    a, b, c = form
    return a*x*x + b*x*y + c*y*y


def resultant(f, g):
    a, b, c = f
    u, v, w = g
    return (c*u-a*w)**2 - (b*w-c*v)*(a*v-b*u)


def main():
    f, g = (1, 1, 2), (1, 3, 17)
    assert resultant(f, g) == 203 and value(f, 94, 1) % 203 == value(g, 94, 1) % 203 == 0
    checked = 0
    for stride in (1, 2, 3, 4, 5, 6, 8, 9, 10, 12, 15, 16, 25, 27, 30, 45, 60):
        for t in range(-2, 3):
            base = tuple(a+t*b for a, b in zip(f, g))
            rotated = tuple(a+stride*b for a, b in zip(base, g))
            assert resultant(base, rotated) == 203*stride**2
            assert sum(a*a for a in base)*sum(b*b for b in rotated) >= 203*stride**2
            product, count = 1, 0
            for x in range(stride):
                for y in range(stride):
                    if gcd(x, y, stride) != 1:
                        continue
                    v, w = value(base, x, y), value(g, x, y)
                    common = gcd(v, stride)
                    assert gcd(v, v+stride*w, stride) == common
                    if gcd(x, y) == 1:
                        initial = gcd(v, w)
                        assert gcd(v, v+stride*w) == initial * gcd(v//initial, stride)
                    product *= common
                    count += 1
            # Raise the geometric-mean inequality to the integer power 3*count.
            slack = 1 if stride % 2 else 2**count
            assert product**6 <= stride**(3*count) * slack
            if stride == 2 and t == 0:
                assert product**6 == stride**(3*count) * slack
            checked += 1
    print(f"{checked} complete primitive periods verified")


if __name__ == "__main__":
    main()
