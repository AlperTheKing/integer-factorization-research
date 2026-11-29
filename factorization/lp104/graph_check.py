"""Check graph cycles against every subset of small, explicitly signed relation sets."""
from itertools import combinations
from math import gcd, isqrt, prod

from graph import CycleGraph, Kernel, Row, require, signature


def check(n, p, q, entries):
    graph = CycleGraph()
    kernel = Kernel()
    signs = [signature(p),signature(q)]
    rows = []
    tested = 0
    for y, base, large in entries:
        factors = tuple(base + large)
        v = prod(a**e for a,e in factors)
        require(gcd(y,n) == 1 and (y*y-v) % n == 0, "invalid test relation")
        row = Row(1,len(entries),y,v,False,tuple(base),prod(a**e for a,e in large))
        rows.append(row)
        unsigned = [(a,e) for a,e in factors if a != -1]
        bit = signs[0](y,v<0,unsigned) ^ signs[1](y,v<0,unsigned)
        graph.add(base,large,bit)
        kernel.insert(row,factors,bit,n)
        count = 0
        split = False
        for k in range(len(rows)+1):
            for chosen in combinations(rows,k):
                tested += 1
                rhs = prod(r.value for r in chosen)
                if rhs < 0 or isqrt(rhs)**2 != rhs:
                    continue
                count += 1
                x = prod(r.y for r in chosen)
                z = isqrt(rhs)
                split |= any(1 < d < n for d in (gcd(x-z,n), gcd(x+z,n)))
        require(count == 1 << graph.nullity == 1 << kernel.nullity, "subset nullity mismatch")
        require(split == graph.productive == kernel.productive, "subset productivity mismatch")
    return tested, graph.productive


def main():
    # The first three double-large-prime edges form a genuinely productive
    # triangle: 12²=13·17, 13²=17·19, 4²=19·13 modulo 77.
    triangle = [(12,[],[(13,1),(17,1)]), (13,[],[(17,1),(19,1)]), (4,[],[(19,1),(13,1)])]
    a, useful = check(77,7,11,triangle)
    require(useful and gcd(12*13*4-13*17*19,77) == 11, "expected productive triangle")
    # Include a negative row, a large-prime square loop, parallel edges, and
    # a single-large-prime edge to the distinguished vertex.
    extra = [(5,[(-1,1),(2,2)],[(13,1)]), (16,[(-1,1),(2,2)],[(13,1)]),
             (38,[],[(17,2)]), (23,[],[(13,1),(17,1)])]
    b,_ = check(77,7,11,triangle+extra)
    print(f"{a+b} exhaustive subsets across prefixes; productive triangle gives gcd 11 of 77.")


if __name__ == "__main__":
    main()
