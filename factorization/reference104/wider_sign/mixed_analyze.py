"""All native signed admission-prefix pairs, using ordinary parity and exact gcds."""
import bisect
import collections
import csv
from dataclasses import dataclass
from functools import cache
import gzip
import itertools
import json
from math import gcd, isqrt, prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIDES = ('positive', 'negative')


def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def write(name, rows):
    with (HERE/name).open('w') as stream:
        csvout = csv.DictWriter(stream, fieldnames=rows[0], delimiter='\t', lineterminator='\n')
        csvout.writeheader()
        csvout.writerows(rows)


@dataclass(frozen=True)
class Row:
    id: str
    value: int
    u: int
    parity: int


def reconstruct(n, rows, support):
    selected = []
    while support:
        bit = support & -support
        selected.append(rows[bit.bit_length()-1])
        support ^= bit
    rhs = prod(r.value for r in selected)
    y = isqrt(rhs)
    assert y*y == rhs
    x = prod(r.u for r in selected) % n
    assert (x*x - rhs) % n == 0
    y %= n
    d = gcd(x-y, n)
    e = gcd(x+y, n)
    if 1 < d < n:
        assert d*e == n
        return dict(factor_hex=f'{d:x}', cofactor_hex=f'{e:x}', x_hex=f'{x:x}',
                    y_hex=f'{y:x}', selected=[r.id for r in selected])
    assert d in (1, n) and e in (1, n)
    return None


def analyze(n, accepted):
    basis = {}
    witness = None
    for i, r in enumerate(accepted):
        v, source = r.parity, 1 << i
        while v:
            high = v.bit_length()-1
            old = basis.get(high)
            if old is None:
                basis[high] = v, source
                break
            v ^= old[0]
            source ^= old[1]
        if not v and witness is None:
            witness = reconstruct(n, accepted, source)
    return len(basis), witness


def study(nhex, ends, ledger):
    n = int(nhex, 16)
    columns = {-1: 0}
    streams, prices = [], []
    for sign in SIDES:
        data = ledger[sign]
        points = [0]
        prefix = [[]]
        expected = int(ends[sign]['rows'])
        assert len(data) == expected
        for price, raw in itertools.groupby(data, lambda r: int(r['positions'])):
            assert price > points[-1]
            batch = []
            for r in raw:
                u = int(r['u_hex'], 16)
                value = int(r['value'])
                factors = [(int(f), int(e)) for f, e in
                           (v.split(':') for v in r['factors'].split(',') if v)]
                assert prod(p**e for p, e in factors) == value
                assert (u*u - value) % n == 0 and gcd(n, u) == 1
                mask = 0
                for p, exp in factors:
                    if exp % 2:
                        mask ^= 1 << columns.setdefault(p, len(columns))
                batch.append(Row(f"{sign[0]}{r['seq']}", value, u, mask))
            points.append(price)
            prefix.append(prefix[-1] + batch)
        assert points[-1] <= int(ends[sign]['positions'])
        streams.append(prefix)
        prices.append(points)
    p, m = prices
    @cache
    def at(i, j):
        return analyze(n, streams[0][i]+streams[1][j])
    def success(i, j):
        return at(i, j)[1] is not None
    def idx(side, cost):
        return bisect.bisect_right(prices[side], cost)-1
    cases = []
    witnesses = []
    corners = []
    for i, a in enumerate(p):
        for j, b in enumerate(m):
            rank, witness = at(i, j)
            yes = witness is not None
            proper_corner = yes and (i == 0 or not success(i-1, j)) and (j == 0 or not success(i, j-1))
            cross_dim = at(i, 0)[0]+at(0, j)[0]-rank
            assert cross_dim >= 0
            separate = success(i, 0) or success(0, j)
            assert yes or not separate
            if yes and not separate:
                assert cross_dim > 0
            if proper_corner:
                corners.append((a+b, a, b))
                if a and b:
                    assert any(x[0] == 'p' for x in witness['selected'])
                    assert any(x[0] == 'n' for x in witness['selected'])
                    witnesses.append(dict(n_hex=nhex, positive=a, negative=b, **witness))
            cases.append(dict(n_hex=nhex, bits=n.bit_length(), positive=a, negative=b,
                              positive_rows=len(streams[0][i]), negative_rows=len(streams[1][j]),
                              rank_positive=at(i, 0)[0], rank_negative=at(0, j)[0],
                              rank_pooled=rank, mixed_dimension=cross_dim, separate=int(separate),
                              pooled=int(yes), onset=int(proper_corner)))
    pos = [cost for cost, a, b in corners if not b]
    neg = [cost for cost, a, b in corners if not a]
    mix = [cost for cost, a, b in corners if a and b]
    # Every generated full SIQS stream reached a productive ordinary dependency.
    assert len(pos) == len(neg) == 1
    best_fixed = min(pos[0], neg[0])
    widths = [int(ends[s]['half_width']) for s in SIDES]
    assert widths[0] == widths[1] and widths[0] > 0
    width = widths[0]
    # All events are paired completed half-intervals, with one half per side.
    last_local = min(int(ends[s]['positions']) for s in SIDES)
    assert last_local % width == 0
    grid = []
    for half in range(1, last_local//width+1):
        local = half*width
        cost = 2*local
        i, j = idx(0, local), idx(1, local)
        grid.append(dict(n_hex=nhex, bits=n.bit_length(), total=cost,
                         pos_rows=len(streams[0][i]), neg_rows=len(streams[1][j]),
                         pooled=int(success(i, j)), separate=int(success(i, 0) or success(0, j)),
                         positive=int(cost >= pos[0]), negative=int(cost >= neg[0]),
                         both_full_traces_cover_budget=int(cost<=last_local)))
    first_equal = next((r['total'] for r in grid if r['pooled']), None)
    first_sep = next((r['total'] for r in grid if r['separate']), None)
    first_genuine = next((r['total'] for r in grid if r['pooled'] and not r['separate']), None)
    # Solo controls beyond their observed cutoff have already succeeded if
    # their own stopped stream, as checked above, has a productive dependency.
    assert first_equal is not None and first_sep is not None
    best = min(c[0] for c in corners)
    return cases, grid, witnesses, dict(n_hex=nhex, bits=n.bit_length(), positive=pos[0], negative=neg[0],
               balanced_pooled=first_equal, balanced_separate=first_sep,
               balanced_genuine=first_genuine, best_single=best_fixed, best_any=best,
               best_mixed_onset=min(mix) if mix else None, mixed_onsets=len(mix),
               rectangles=len(cases), half_width=width)


def main():
    ends = collections.defaultdict(dict)
    for r in read(HERE/'mixed_native_streams.tsv'):
        ends[r['n_hex']][r['sign']] = r
    ledger = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in read(HERE/'mixed_native_rows.tsv.gz'):
        ledger[r['n_hex']][r['sign']].append(r)
    cases, grids, witnesses, summaries = [], [], [], []
    for nhex in ends:
        cells, grid, proofs, result = study(nhex, ends[nhex], ledger[nhex])
        cases.extend(cells)
        grids.extend(grid)
        witnesses.extend(proofs)
        summaries.append(result)
    write('mixed_native_prefixes.tsv', cases)
    write('mixed_native_equal.tsv', grids)
    write('mixed_native_summary.tsv', summaries)
    (HERE/'mixed_native_witnesses.json').write_text(json.dumps(witnesses, indent=2, sort_keys=True)+'\n')
    print('inputs', len(summaries), 'prefix rectangles', len(cases), 'equal allocations', len(grids),
          'genuine minimum corners', len(witnesses))
    for bits in (80, 96):
        rows = [r for r in summaries if r['bits'] == bits]
        print(bits, {k: sum(r[k] for r in rows) for k in
                     ('positive','negative','balanced_pooled','balanced_separate','best_single','best_any')},
              'balanced gains from sharing',sum(r['balanced_pooled']<r['balanced_separate'] for r in rows),
              'any beats both',sum(r['best_any']<r['best_single'] for r in rows))


if __name__ == '__main__':
    main()
