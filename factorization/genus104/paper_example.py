"""Check the two post-stage-one elliptic points in Cosset, section 3.4."""
from math import gcd, lcm, prod


def primes_of(n):
    divisor = 2
    while divisor * divisor <= n:
        if n % divisor == 0:
            yield divisor
            while n % divisor == 0:
                n //= divisor
        divisor += 1
    if n > 1:
        yield n


def multiply(n, point, a2, a4, p):
    def add(left, right):
        if left is None:
            return right
        if right is None:
            return left
        x, y = left
        u, v = right
        if x == u and (y + v) % p == 0:
            return None
        if x == u:
            slope = (3 * x * x + 2 * a2 * x + a4) * pow(2 * y, -1, p) % p
        else:
            slope = (v - y) * pow(u - x, -1, p) % p
        z = (slope * slope - a2 - x - u) % p
        return z, (slope * (x - z) - y) % p

    total = None
    while n:
        if n & 1:
            total = add(total, point)
        point = add(point, point)
        n //= 2
    return total


def inspect(p, d, roots, x):
    # The change X=d*x, Y=d^2*y turns d*y^2=prod(x-r) into a monic cubic.
    transformed = [d * r % p for r in roots]
    a2 = -sum(transformed) % p
    a4 = sum(transformed[i] * transformed[(i + 1) % 3] for i in range(3)) % p
    point = d * x % p, d * d % p
    assert (point[1] ** 2 - prod(point[0] - r for r in transformed)) % p == 0
    assert len(set(transformed)) == 3
    squares = {y * y % p for y in range(1, p)}
    card = 1
    for value in range(p):
        rhs = prod(value - r for r in transformed) % p
        card += 1 if rhs == 0 else 2 * (rhs in squares)
    assert multiply(card, point, a2, a4, p) is None
    order = card
    for q in primes_of(card):
        while order % q == 0 and multiply(order // q, point, a2, a4, p) is None:
            order //= q
    return card, order


def main():
    primes = 58027, 83003
    n = prod(primes)
    curves = (
        (734346861, [1, pow(25, -1, n), pow(121, -1, n)], 3455587574),
        (2791313056, [1, 25, 121], 3222355131),
    )
    endpoints = {}
    for i, (d, roots, x) in enumerate(curves, 1):
        assert gcd(d, n) == 1 and (prod(x - r for r in roots) - d) % n == 0
        for p in primes:
            card, order = inspect(p, d, roots, x)
            print(f"E{i} p={p} cardinality={card} endpoint_order={order}")
            endpoints[i, p] = order
    assert endpoints[1, 83003] == 631 and endpoints[2, 83003] == 73
    assert endpoints[2, 58027] != 1 and 73 % endpoints[2, 58027] != 0
    reported_j = 2 * 3 * 5 * 11 * 19 * 73 * 631
    reported_e = lcm(2 * 7 * 631, 2 * 3 * 5 * 19 * 73)
    print(f'reported_J_order={reported_j} reported_image_order={reported_e}')
    print(f'reported_J_order % reported_image_order = {reported_j % reported_e}')


if __name__ == "__main__":
    main()
