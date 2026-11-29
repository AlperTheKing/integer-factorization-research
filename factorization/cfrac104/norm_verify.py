"""Check the k=1 interval sieve against unreduced integer convergents and direct trial division."""
import argparse
import itertools
import subprocess
from collections import Counter
from math import gcd, isqrt, prod
from pathlib import Path

from bench_report import records


def prime_base(n):
    primes = [2]
    for p in itertools.count(3, 2):
        if all(p % t for t in range(3, isqrt(p) + 1, 2)) and pow(n, (p-1)//2, p) == 1:
            primes.append(p)
            if len(primes) == 73:
                return primes


def bases(n):
    root = isqrt(n)
    m, d, quotient = 0, 1, root
    old, current = (1, 0), (root, 1)
    while True:
        x, y = current
        previous_x, previous_y = old
        a = x*x - n*y*y
        b = x*previous_x - n*y*previous_y
        c = previous_x*previous_x - n*previous_y*previous_y
        assert b*b-a*c == n and abs(x*previous_y - previous_x*y) == 1
        yield a, b, c, x, previous_x
        m = quotient*d - m
        assert (n-m*m) % d == 0
        d = (n-m*m)//d
        quotient = (root+m)//d
        old, current = current, (quotient*x+previous_x, quotient*y+previous_y)


def expected(n, radius, count, family):
    primes = prime_base(n)
    stream = bases(n)
    target = isqrt(2*n)
    size = 2*radius + 1
    for j in range(count):
        if family:
            window = itertools.islice(stream, radius if family == 2 else 1)
            a, b, c, x, previous = min(window, key=lambda f: abs(radius*abs(f[0])-target))
            left = (2*abs(b)+abs(a))//(2*abs(a)) - radius
        else:
            x, previous = 1, isqrt(n)
            a, b, c = 1, previous, previous*previous-n
            left = -(j//2+1)*size if j%2 else j//2*size
        for t in range(left, left + size):
            norm = (a*t+2*b)*t+c
            source = (x*t+previous) % n
            assert norm and source*source % n == norm % n
            residual = abs(norm)
            odd = {-1} if norm < 0 else set()
            for p in primes:
                while residual % p == 0:
                    residual //= p
                    odd.symmetric_difference_update({p})
            if residual < 128*primes[-1]:
                if residual > 1:
                    odd.add(residual)
                yield j+1, source, norm, residual, odd


class Squares:
    """Track independent signed support rows; reconstruct the actual integer square for each dependency."""
    def __init__(self):
        self.rows = []
        self.sources = set()
        self.pivots = {}

    def add(self, n, x, norm, odd):
        if x in self.sources:
            return 0
        self.sources.add(x)
        mask = 1 << len(self.rows)
        self.rows.append((x,norm))
        cols = set(odd)
        while cols:
            key = max(cols)
            if key not in self.pivots:
                self.pivots[key] = cols,mask
                return 0
            row, witness = self.pivots[key]
            cols ^= row
            mask ^= witness
        indices = []
        while mask:
            bit = mask & -mask
            indices.append(bit.bit_length()-1)
            mask ^= bit
        z = prod(self.rows[i][1] for i in indices)
        y = isqrt(z)
        assert y*y == z
        x = prod(self.rows[i][0] for i in indices) % n
        assert x*x % n == z % n
        for d in (gcd(x-y,n),gcd(x+y,n)):
            if 1 < d < n:
                return d
        return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("trace", type=Path)
    ap.add_argument("inputs", type=Path)
    args = ap.parse_args()
    labels = {int(r["n_hex"],16): tuple(int(r[k],16) for k in ("p_hex","q_hex"))
              for r in records(args.inputs)}
    data = list(labels)
    # Widths 72, 76, 84, 96, 104 from the first seed, both endpoints from the second.
    specs = [(data[i],r,4,mode) for i in (0,4,12,24,32,66,98)
             for r in (4,23,64) for mode in (0,1,2)]
    # Longer scans test constructive stops as well as exhausted progressions.
    specs += [(data[i],256,64,2) for i in (0,1,2,3)]
    body = "".join(f"{n:x} {r} {count} {family}\n" for n,r,count,family in specs)
    result = subprocess.run([str(args.trace.resolve())],input=body,capture_output=True,text=True,check=True)
    output = iter(result.stdout.splitlines())
    verified = Counter()
    for n,r,count,family in specs:
        assert next(output) == f"I {n:x} {r} {count} {family}"
        model = Squares()
        terms = expected(n,r,count,family)
        found = full = part = 0
        for poly,x,norm,rest,odd in terms:
            actual = next(output)
            assert actual == f"{x:x} {norm:x} {rest:x}", (n,r,count,family,actual,poly)
            full += rest == 1
            part += rest != 1
            found = model.add(n,x,norm,odd)
            if found:
                break
        end = next(output).split()
        tag, fs, ps, polys, last, divisor = end
        assert tag == "E" and (int(fs),int(ps)) == (full,part)
        assert int(polys) == (poly if found else count) and int(last) == prime_base(n)[-1]
        actual = int(divisor,16)
        assert bool(found) == bool(actual)
        if found:
            assert found in labels[n] and actual in labels[n]
        verified["productive" if found else "exhausted"] += 1
        verified["accepted_rows"] += full+part
        verified["sieved_positions"] += int(polys)*(2*r+1)
    assert next(output,None) is None
    print("policies",len(specs),"inputs",len({s[0] for s in specs}),*itertools.chain.from_iterable(verified.items()))


if __name__ == "__main__":
    main()
