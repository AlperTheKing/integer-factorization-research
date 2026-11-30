"""Minimize painted polynomial support of a splitting square in a finite MPQS horizon."""
import argparse
import csv
from collections import defaultdict, deque
from fractions import Fraction
from math import gcd, isqrt, log
from pathlib import Path
import sys

from budget import archive
from frontier import encode


def bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


def insert(pivots, vector):
    while vector:
        pivot = vector.bit_length() - 1
        if pivot not in pivots:
            pivots[pivot] = vector
            return
        vector ^= pivots[pivot]


def first_productive(polys):
    seen = {}
    for ordinal, poly in enumerate(polys, 1):
        for row in poly.rows:
            insert(seen, row.vector)
        if 0 in seen:
            return ordinal
    return None


def affine_supports(rows):
    # Full elimination on signed integer valuations, retaining the tag and
    # provenance. Every vanishing parity row supplies an independent kernel vector.
    pivots = {}
    productive = None
    null = []
    for index, row in enumerate(rows):
        parity = row.vector >> 1
        tag = row.vector & 1
        support = 1 << index
        while parity:
            pivot = parity.bit_length() - 1
            if pivot not in pivots:
                pivots[pivot] = parity, tag, support
                break
            other, other_tag, other_support = pivots[pivot]
            parity ^= other
            tag ^= other_tag
            support ^= other_support
        else:
            if tag:
                if productive is None:
                    productive = support
                    continue
                support ^= productive
            null.append(support)
    return productive, null


def candidates(first, null):
    support = first
    yield support
    for step in range(1, 1 << len(null)):
        # Consecutive reflected Gray codes toggle the index of the low bit of step.
        support ^= null[(step & -step).bit_length() - 1]
        yield support


def split(n, rows, mask):
    x = y2 = 1
    for index in bits(mask):
        row = rows[index]
        x = x * row.y % n
        y2 *= row.rhs
    if y2 <= 0:
        raise ValueError('negative signed square')
    y = isqrt(y2)
    if y*y != y2 or (x*x - y2) % n:
        raise ValueError('incorrect rational square')
    return gcd(x-y,n)


def schedule(polys, order, pilot=False):
    """Paint full groups in the stated order; a pilot paints each head just once."""
    pivots = {}
    paid = 0
    if pilot:
        for poly in polys:
            head = poly.length // 8
            for row in poly.rows:
                if row.index < head:
                    insert(pivots, row.vector)
            paid += head
            if 0 in pivots:
                return paid
    for index in order:
        poly = polys[index]
        head = poly.length // 8 if pilot else 0
        for row in poly.rows:
            if row.index >= head:
                insert(pivots, row.vector)
        paid += poly.length - head
        if 0 in pivots:
            return paid
    raise ValueError('whole supplied horizon failed')


def peel_survivors(rows):
    """Remove any row uniquely contributing a bit to signed integer parity."""
    owners = defaultdict(set)
    row_bits = [tuple(bits(row.vector >> 1)) for row in rows]
    for index, cols in enumerate(row_bits):
        for col in cols:
            owners[col].add(index)
    leaves = deque(col for col, members in owners.items() if len(members) == 1)
    active = set(range(len(rows)))
    while leaves:
        col = leaves.popleft()
        if len(owners[col]) != 1:
            continue
        index, = owners[col]
        active.remove(index)
        for neighbor in row_bits[index]:
            members = owners[neighbor]
            members.remove(index)
            if len(members) == 1:
                leaves.append(neighbor)
    return sum(1 << i for i in active)


def groups_cover(mask, masks, lengths):
    return sum(length for m, length in zip(masks, lengths) if mask & m)


def geometry_score(raw, n):
    length, displacement, a, b, k, _, _ = raw
    values = []
    for s in range(16):
        x = ((2*s+1)*length)//32
        y = a*(x-displacement)+b
        q, rem = divmod(y*y-k*n,a)
        if rem:
            raise ValueError('nonintegral polynomial value')
        values.append(log(max(1,abs(q))))
    return sum(values)


def measure(n, p, q, polys, raw):
    rows = []
    labels = []
    group_masks = []
    for g, poly in enumerate(polys):
        start = len(rows)
        group_masks.append(((1 << len(poly.rows))-1) << start)
        for row in poly.rows:
            labels.append((g+1,row.index))
            rows.append(row)
    first, null = affine_supports(rows)
    assert first is not None
    lengths = [g.length for g in polys]
    ref = sum(lengths)
    block_sizes = (1,2,4,8,16)
    best = {size:ref+1 for size in block_sizes}
    lengths_by_size = {size:[sum(lengths[i:i+size]) for i in range(0,len(polys),size)]
                       for size in block_sizes}
    witness = None
    used_rows = 0
    must_groups = set(range(len(polys)))
    for support in candidates(first, null):
        used_rows |= support
        groups = [i for i, mask in enumerate(group_masks) if mask & support]
        must_groups.intersection_update(groups)
        if split(n,rows,support) not in (p,q):
            raise ValueError('CRT classification produced a trivial gcd')
        for size in block_sizes:
            cost = sum(lengths_by_size[size][j] for j in {i//size for i in groups})
            if cost < best[size]:
                best[size] = cost
                if size == 1:
                    witness = support
    assert all(best[a] <= best[b] for a,b in zip(block_sizes, block_sizes[1:]))
    g = split(n,rows,witness)
    assert g in (p,q)
    peeled = peel_survivors(rows)
    assert used_rows & ~peeled == 0
    # The productive coset spans the ordinary parity kernel over F2.
    union_kernel = first
    for ordinary in null:
        union_kernel |= ordinary
    assert used_rows == union_kernel
    peel_cost = groups_cover(peeled, group_masks, lengths)
    kernel_cost = groups_cover(used_rows, group_masks, lengths)
    required_cost = sum(lengths[i] for i in must_groups)
    assert required_cost <= best[1] <= kernel_cost <= peel_cost <= ref
    ordinary_order = range(len(polys))
    assert schedule(polys,ordinary_order) == ref
    # All orderings and stopping charges use the identical generated horizon.
    geometric = sorted(ordinary_order, key=lambda i: geometry_score(raw[i],n))
    retained = sorted(ordinary_order, key=lambda i:-Fraction(len(polys[i].rows),lengths[i]))
    pilot = sorted(ordinary_order, key=lambda i:-Fraction(sum(r.index < lengths[i]//8
                         for r in polys[i].rows),lengths[i]//8))
    return [len(polys),len(rows),len(null)+1,1<<len(null),ref,
            *(best[size] for size in block_sizes),required_cost,kernel_cost,peel_cost,
            schedule(polys,geometric),schedule(polys,pilot,True),schedule(polys,retained),
            g,n//g,','.join(f'{labels[i][0]}:{labels[i][1]}' for i in bits(witness))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('labels',type=Path)
    parser.add_argument('original_geometry',type=Path)
    parser.add_argument('prior_ledger',type=Path)
    args = parser.parse_args()
    raw = archive(args.original_geometry)
    with args.labels.open() as f:
        labels={r['n_hex']:(int(r['p_hex'],16),int(r['q_hex'],16))
                for r in csv.DictReader(f,delimiter='\t')}
    with args.prior_ledger.open() as f:
        previous=list(csv.DictReader(f,delimiter='\t'))
    writer=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    writer.writerow('seed id bits n_hex polys rows nullity productive_supports original minimum block2 block4 block8 block16 indispensable kernel_union peeling geometry pilot_eighth retained_density factor cofactor witness'.split())
    for rec in previous:
        hx=rec['n_hex']
        n=int(hx,16)
        p,q=labels[hx]
        bound=int(rec['rank1_positions'])
        end=paid=0
        while paid < bound:
            paid += raw[hx][end][0]
            end += 1
        assert paid==bound
        source=raw[hx][:end]
        family,=encode(n,p,q,[source])
        assert first_productive(family)==end
        writer.writerow([rec['seed'],rec['id'],rec['bits'],hx,*measure(n,p,q,family,source)])


if __name__=='__main__':
    main()
