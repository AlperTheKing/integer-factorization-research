"""Independent test of square-congruence productivity for a known synthetic n=pq.

The factors are available only to this retrospective verifier.
"""
from collections import defaultdict, deque
from functools import cache
from math import gcd


class TwoPart:
    """Exponent of a field element in the cyclic 2-primary quotient."""

    def __init__(self, p):
        self.p = p
        self.order = (p - 1) & -(p - 1)
        self.odd = (p - 1) // self.order
        g = 2
        while pow(g, (p - 1)//2, p) != p - 1:
            g += 1
        self.g = pow(g, self.odd, p)
        self.table = None
        if self.order <= 4096:
            self.table = {}
            z = 1
            for i in range(self.order):
                self.table[z] = i
                z = z*self.g % p
            if len(self.table) != self.order or z != 1:
                raise ArithmeticError("invalid 2-primary generator")

    def exponent(self, x):
        z = pow(x % self.p, self.odd, self.p)
        if self.table is not None:
            return self.table[z]
        # Recover one low bit at a time for larger 2-parts.
        value = 0
        inv = pow(self.g, -1, self.p)
        for bit in range(self.order.bit_length()-1):
            if pow(z, self.order >> (1+bit), self.p) != 1:
                value += 1 << bit
                z = z*inv % self.p
            inv = inv*inv % self.p
        if z != 1:
            raise ArithmeticError("failed 2-primary exponent")
        return value


def peel(rows):
    """A relation with a unique odd prime/sign entry cannot belong to any dependency."""
    by_column = defaultdict(set)
    columns = {}
    for y, (negative, factors) in rows.items():
        cols = [ell for ell, exp in factors if exp % 2]
        if negative:
            cols.append(-1)
        columns[y] = cols
        for ell in cols:
            by_column[ell].add(y)
    queue = deque(ell for ell, ids in by_column.items() if len(ids) == 1)
    while queue:
        ids = by_column[queue.popleft()]
        if len(ids) != 1:
            continue
        y, = ids
        for ell in columns.pop(y):
            ids = by_column[ell]
            ids.remove(y)
            if len(ids) == 1:
                queue.append(ell)
    return columns


def signature(p):
    log = TwoPart(p)
    prime_log = cache(log.exponent)

    def bit(y, negative, factors):
        s = 2*log.exponent(y) - negative*(log.order//2)
        s -= sum(exp*prime_log(ell) for ell, exp in factors)
        if s % log.order:
            raise ValueError("relation fails at a certified prime divisor")
        return (s//log.order) & 1
    return bit


def elimination(rows, bit=None):
    reduced = peel(rows)
    basis, index = {}, {}
    free, productive = 0, False
    for y, cols in reduced.items():
        mask = bit(y, *rows[y]) if bit else 0
        for ell in cols:
            j = index.setdefault(ell, len(index) + 1)
            mask |= 1 << j
        while mask > 1:
            top = mask.bit_length() - 1
            if top not in basis:
                basis[top] = mask
                break
            mask ^= basis[top]
        else:
            free += 1
            productive |= bool(mask)
    return free, productive


def classify(n, p, q, rows):
    if p*q != n or p == q or min(p, q) <= 2:
        raise ValueError("expected different known odd prime factors")
    units = {}
    split = False
    for y, relation in rows.items():
        g = gcd(y, n)
        if g == 1:
            units[y] = relation
        elif g != n:
            split = True
    a, b = signature(p), signature(q)
    nullity, different_signs = elimination(units, lambda y, s, f: a(y,s,f) ^ b(y,s,f))
    if len(units) != len(rows):
        # Nonunit sources divisible by n give no proper gcd in a square
        # product using them: both constructed square roots then vanish.
        nullity, _ = elimination(rows)
    return nullity, split or different_signs
