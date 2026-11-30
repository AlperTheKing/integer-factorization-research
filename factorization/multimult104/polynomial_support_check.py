"""Replay all signed-square dependencies without using CRT signs or the input factors."""
import argparse
import csv
from math import gcd, isqrt
from pathlib import Path

from budget import archive


def reconstruct(geometry, n):
    rows = []
    prime_columns = {}
    for group, (length, displacement, a, b, k, base, accepted) in enumerate(geometry):
        for index, reported in accepted:
            y = abs(a*(index-displacement)+b)
            rhs = y*y - k*n
            sign = int(rhs < 0)
            value, remainder = divmod(abs(rhs), reported)
            assert remainder == 0
            parity = sign
            for prime in set(base):
                odd = False
                while value % prime == 0:
                    value //= prime
                    odd = not odd
                if odd:
                    col = prime_columns.setdefault(prime,len(prime_columns)+1)
                    parity ^= 1 << col
            assert value == 1
            value = reported
            div = 2
            while div*div <= value:
                odd = False
                while value % div == 0:
                    value //= div
                    odd = not odd
                if odd:
                    col = prime_columns.setdefault(div,len(prime_columns)+1)
                    parity ^= 1 << col
                div += 1 if div == 2 else 2
            if value > 1:
                col = prime_columns.setdefault(value,len(prime_columns)+1)
                parity ^= 1 << col
            assert gcd(y*rhs,n)==1
            rows.append((group,index,y,rhs,parity))
    return rows


def indices(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length()-1
        mask ^= low


def check(n, geometry, record):
    rows = reconstruct(geometry,n)
    ordinary = []
    pivots = {}
    for i,(_,_,_,_,v) in enumerate(rows):
        support = 1 << i
        while v:
            low = v & -v
            if low not in pivots:
                pivots[low] = v,support
                break
            old, previous = pivots[low]
            v ^= old
            support ^= previous
        else:
            ordinary.append(support)
    d = len(ordinary)
    assert d == int(record['nullity'])
    sizes = (1,2,4,8,16)
    group_length = [g[0] for g in geometry]
    minima = {size:sum(group_length)+1 for size in sizes}
    total = 0
    all_support = set()
    mandatory = set(range(len(geometry)))
    expected = {tuple(map(int,part.split(':'))) for part in record['witness'].split(',')}
    found = False
    for k in range(1,1<<d):
        mask = 0
        for j in indices(k):
            mask ^= ordinary[j]
        x, y2 = 1,1
        used = set()
        loc = set()
        for j in indices(mask):
            g,i,y,v,_ = rows[j]
            used.add(g)
            loc.add((g+1,i))
            x=x*y%n
            y2*=v
        assert y2>0
        root=isqrt(y2)
        assert root*root==y2 and (x*x-y2)%n==0
        factor=gcd(x-root,n)
        if factor==1 or factor==n:
            continue
        total += 1
        if loc==expected:
            assert factor==int(record['factor']) and factor*int(record['cofactor'])==n
            found=True
        mandatory.intersection_update(used)
        all_support.update(used)
        for size in sizes:
            occupied={g//size for g in used}
            cost=sum(group_length[g] for g in range(len(geometry)) if g//size in occupied)
            minima[size]=min(minima[size],cost)
    assert found and total==int(record['productive_supports'])==1<<(d-1)
    for size,column in zip(sizes,['minimum','block2','block4','block8','block16']):
        assert minima[size]==int(record[column])
    assert sum(group_length[g] for g in mandatory)==int(record['indispensable'])
    assert sum(group_length[g] for g in all_support)==int(record['kernel_union'])
    return (1<<d)-1,total


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('original_geometry',type=Path)
    p.add_argument('ledger',type=Path)
    a=p.parse_args()
    values=archive(a.original_geometry)
    total=productive=cases=0
    with a.ledger.open() as f:
        for r in csv.DictReader(f,delimiter='\t'):
            hx=r['n_hex']
            polys=values[hx][:int(r['polys'])]
            all_count,success=check(int(hx,16),polys,r)
            total+=all_count
            productive+=success
            cases+=1
    print(f'{cases} inputs, {total} nonempty signed-square supports, {productive} proper gcds')


if __name__=='__main__':
    main()
