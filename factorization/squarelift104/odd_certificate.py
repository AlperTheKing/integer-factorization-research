"""Certify the absence of odd roots of unity in fixed rational SIQS generators."""
import argparse
import collections
import csv
from functools import lru_cache
import math
from pathlib import Path


def primes_through(n):
    flags = bytearray(b'\x01') * (n + 1)
    for i in range(2, math.isqrt(n) + 1):
        if flags[i]:
            flags[i*i::i] = bytes((n-i*i)//i+1)
    return [i for i in range(2, n+1) if flags[i]]


SMALL = primes_through(4096)
ODD_DEGREES = SMALL[1:]


def is_unit(x):
    x = abs(x)
    return x != 0 and x & (x - 1) == 0


def exact_root(n, exponent):
    if exponent == 2:
        root = math.isqrt(n)
        return root if root*root == n else None
    low, high = 1, 1 << ((n.bit_length() + exponent - 1) // exponent)
    while low + 1 < high:
        mid = (low + high) // 2
        if mid**exponent <= n:
            low = mid
        else:
            high = mid
    return next((r for r in (low, high) if r**exponent == n), None)


@lru_cache(maxsize=None)
def power_filter(degree):
    # A nonzero d-th power has (r-1)/d-th power 1 mod any prime r = 1 mod d.
    for prime in SMALL:
        if (prime-1)%degree==0:
            return prime, {pow(x,degree,prime) for x in range(prime)}
    return None


@lru_cache(maxsize=65536)
def odd_content(n):
    """Odd part of gcd of all prime valuations of n, without factoring n."""
    if n < 2 or n.bit_length() > SMALL[-1]:
        raise ValueError('outside the stored degree range')
    content = 1
    for degree in ODD_DEGREES:
        if degree >= n.bit_length():
            break
        filt = power_filter(degree)
        if filt and n%filt[0] not in filt[1]:
            continue
        while (root := exact_root(n, degree)) is not None:
            n = root
            content *= degree
    return content


def valuations(x, primes, scale, row):
    for p in primes:
        if x == 1: break
        if x % p == 0:
            e = 0
            while x % p == 0:
                x //= p
                e += 1
            row[p] = row.get(p,0) + scale*e
    return x


def coprime_atoms(values):
    """Split only where two supports intersect. No factorization oracle."""
    atoms = set(values) - {1}
    while True:
        parts = sorted(atoms)
        for i,a in enumerate(parts):
            for b in parts[i+1:]:
                g = math.gcd(a,b)
                if g > 1:
                    atoms.difference_update((a,b))
                    atoms.update(x for x in (g,a//g,b//g) if x>1)
                    break
            else:
                continue
            break
        else:
            return sorted(atoms)


def overlapping_parts(values):
    # Within small blocks ordinary division is cheap. A product tree over
    # the blocks propagates the whole product modulo each block squared.
    blocks = [values[i:i+32] for i in range(0,len(values),32)]
    levels = [[math.prod(b) for b in blocks]]
    while len(levels[-1]) > 1:
        row = levels[-1]
        levels.append([math.prod(row[i:i+2]) for i in range(0,len(row),2)])
    remainders = levels.pop()
    for level in reversed(levels):
        remainders = [remainders[i//2] % (m*m) for i,m in enumerate(level)]
    for rem,block in zip(remainders,blocks,strict=True):
        for c in block:
            # c^2 divides block_product^2, hence rem/c == product/c modulo c.
            yield math.gcd(c,rem//c)


def private_cofactor(c, others):
    while (g := math.gcd(c, others)) > 1:
        c //= g
    return c


def localized_rank(rows):
    """Count invertible pivots at every odd prime using exact integer operations."""
    rows = [{k:v for k,v in r.items() if v} for r in rows]
    pivots = 0
    while True:
        rows = [r for r in rows if r]
        if not rows: break
        incidence = collections.Counter(k for r in rows for k in r)
        choices = ((incidence[k], abs(a), len(r), i, k)
                   for i,r in enumerate(rows) for k,a in r.items() if is_unit(a))
        choice = min(choices, default=None)
        if choice is None: break
        i,k = choice[-2:]
        pivot = rows.pop(i)
        a = pivot[k]
        for r in rows:
            if k not in r: continue
            b = r[k]
            for j in r.keys() | pivot.keys():
                x = a*r.get(j,0) - b*pivot.get(j,0)
                if x: r[j] = x
                elif j in r: del r[j]
            if r:
                content = min(abs(x) & -abs(x) for x in r.values())
                if content > 1:
                    for j in r: r[j] //= content
        pivots += 1
    return pivots, rows


def representatives(n, u, mode):
    # Each (a,b) has a == +/- b*u modulo n. Exact equality of h is
    # checked downstream, including rational cancellations across variants.
    yield abs(u), 1
    if mode == 'native': return
    reduced = (u+n//2) % n-n//2
    for center in {u,reduced}:
        for j in (-2,-1,0,1,2):
            yield abs(center+j*n), 1
    if mode == 'rational':
        for b in (2,3,5,7,11,13):
            center = (b*u+n//2) % n-n//2
            for j in (-1,0,1):
                yield abs(center+j*n), b


def certify(n, original, mode):
    inputs, residuals, seen = [], [], set()
    den_factors = {}
    for u,v in original:
        if not v or (u*u-v) % n or math.gcd(u*v,n) != 1:
            raise ValueError('invalid modular unit relation')
        if v not in den_factors:
            vf = {}
            if valuations(abs(v),SMALL,-1,vf) != 1:
                raise ValueError('rhs outside the 4096-smooth input contract')
            den_factors[v] = vf
        for y,b in representatives(n,u,mode):
            den = b*b*v
            if math.gcd(b,n) != 1 or (y*y-den)%n: raise ValueError('invalid rational representative')
            g = math.gcd(y*y,abs(den))
            h = (y*y//g, den//g)
            if h == (1,1) or h in seen: continue
            seen.add(h)
            inputs.append((y,v,b))
    primes = sorted(set(SMALL[:25]).union(*(d.keys() for d in den_factors.values())))
    vectors = []
    for y,v,b in inputs:
        r = den_factors[v].copy()
        if b != 1: r[b] = r.get(b,0)-2
        residuals.append(valuations(y,primes,2,r))
        vectors.append(r)
    remaining = list(range(len(inputs)))
    while remaining:
        cofactors = [residuals[i] for i in remaining]
        keep = []
        for i,other_gcd in zip(remaining, overlapping_parts(cofactors), strict=True):
            c = residuals[i]
            private = private_cofactor(c, other_gcd)
            if private == 1 or odd_content(private) != 1:
                keep.append(i)
        if len(keep)==len(remaining): break
        remaining = keep
    peeled = len(inputs)-len(remaining)
    atoms = coprime_atoms(residuals[i] for i in remaining)
    compressed = []
    for i in remaining:
        row = vectors[i]
        rest = {}
        if valuations(residuals[i], atoms, 2, rest)!=1:
            raise ArithmeticError('atom division failed')
        for atom,e in rest.items():
            # An atom represents disjoint prime coordinates. Only its odd content
            # matters over Z[1/2], so its column can be scaled by that factor.
            row[-atom] = e * odd_content(atom)
        compressed.append(row)
    pivots, tail = localized_rank(compressed)
    return dict(physical=len(original), unique=len(inputs), private=peeled, local=pivots,
                zero=len(remaining)-pivots-len(tail), tail=len(tail)),tail


def test_certificate():
    for n,u,v in ((721,27,8),(91,8,-27),(217,27,512)):
        counts,tail=certify(n,[(u,v),(-u,v)],'native')
        assert counts['unique']==1 and len(tail)==1
    for i in range(1,33):
        for x in (5,15,35,30):
            odd=i//(i & -i)
            assert odd_content(x**i)==odd
    for vals in ([1], [9,27,25,49,75], [2**i if i%2 else 3**i for i in range(200)]):
        product=math.prod(vals)
        assert list(overlapping_parts(vals))==[math.gcd(c,product//c) for c in vals]
    assert localized_rank([{2:2,3:1},{2:1,3:2}])[1]  # determinant 3
    assert localized_rank([{2:2,3:1},{2:1,3:1}])==(2,[])
    print('power, overlap, localized pivot and three true cube-root controls passed')


def main():
    pp = argparse.ArgumentParser(description=__doc__)
    pp.add_argument('input', type=Path, nargs='?')
    pp.add_argument('--check',action='store_true')
    pp.add_argument('--modes', nargs='+', choices=('native','shift','rational'), default=['native'])
    pp.add_argument('--panels',nargs='+',choices=('expanded','holdout','combined052'))
    pp.add_argument('--limit',type=int,help='maximum number of cases per panel')
    args = pp.parse_args()
    if args.check:
        test_certificate()
        return
    if args.input is None: pp.error('row archive required')
    from odd_rows import read_cases
    import sys
    out = None
    for panel,ci,n,rows in read_cases(args.input):
        if args.panels and panel not in args.panels: continue
        if args.limit is not None and ci>=args.limit: continue
        for mode in args.modes:
            counts, tail = certify(n,rows,mode)
            record = dict(panel=panel,case=ci,n_hex=f'{n:x}',bits=n.bit_length(),mode=mode,**counts)
            if out is None:
                out = csv.DictWriter(sys.stdout, fieldnames=record,delimiter='\t',lineterminator='\n')
                out.writeheader()
            out.writerow(record)
            if tail:
                print(f'unresolved residual at {n:x} with {len(tail)} rows',file=sys.stderr)


if __name__=='__main__':
    main()
