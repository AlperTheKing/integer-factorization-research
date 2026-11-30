"""Compare identical native raw SIQS rows under progressively less restrictive LP matching."""
import bisect
import collections
from dataclasses import dataclass
from math import gcd, isqrt, prod
from pathlib import Path
import json
import sys

from mixed_analyze import HERE, SIDES, read, write
sys.path.insert(0, str(HERE.parents[1]/'multimult104'))
from frontier import Polynomial, signature, thresholds

MODES = ('private', 'shared', 'linked', 'factored')


@dataclass
class Raw:
    side: int
    pos: int
    name: str
    lhs: int
    rhs: int
    key: int
    base: tuple
    tail: tuple
    char: int


@dataclass
class Encoded:
    vector: int
    support: int


def powers(text):
    return tuple((int(p), int(e)) for p,e in (s.split(':') for s in text.split(',') if s))


def parse(n, p, q, data):
    characters = [signature(p), signature(q)]
    rows = []
    for d in data:
        side = SIDES.index(d['sign'])
        u, rhs, key = int(d['u_hex'],16), int(d['value']), int(d['residual'])
        a, t, all_pf = (powers(d[name]) for name in ('base_factors','residual_factors','factors'))
        assert gcd(n, u) == gcd(n, key) == 1 and (u*u-rhs) % n == 0
        assert prod(p**e for p,e in a) * key == rhs and prod(p**e for p,e in t) == key
        assert prod(p**e for p,e in all_pf) == rhs
        pf = [(p,e) for p,e in all_pf if p>0]
        char = characters[0](u,rhs<0,pf) ^ characters[1](u,rhs<0,pf)
        rows.append(Raw(side,int(d['positions']),d['sign'][0]+d['seq'],u,rhs,key,a,t,char))
    return rows


def solitary(name, mask, indices):
    for p, e in name:
        if e % 2:
            mask ^= 1 << indices.setdefault(p, len(indices)+1)
    return mask


def representations(rows, prices, mode):
    indices = {}
    tables = [{c:[] for c in price} for price in prices]
    groups = collections.defaultdict(lambda: [[], []])
    in_base = {p for r in rows for p,e in r.base if e % 2}
    composite_support = {p for r in rows if r.key != 1 and r.tail != ((r.key,1),)
                         for p,e in r.tail if e % 2}
    coupled = in_base | composite_support if mode == 'factored' else in_base
    for i, r in enumerate(rows):
        v = solitary(r.base, r.char, indices)
        prime = r.tail == ((r.key,1),)
        numeric = r.key == 1 or (mode in ('linked','factored') and prime and r.key in coupled)
        if mode == 'factored' and not prime:
            numeric = True
        if numeric:
            v = solitary(r.tail, v, indices)
            tables[r.side][r.pos].append(Encoded(v,1 << i))
            continue
        groups[r.key][r.side].append((i, v))
    for key, group in groups.items():
        across = all(group) and mode != 'private'
        # Within each side, s occurrences create s-1 free even combinations.
        # A key shared with the other side also needs one charged anchor per
        # side. Anchor availability depends on that side's own first release.
        for side, items in enumerate(group):
            if not items:
                continue
            first, v0 = items[0]
            if across:
                col = 1 << indices.setdefault(('tail',key), len(indices)+1)
                tables[side][rows[first].pos].append(Encoded(v0 ^ col,1 << first))
            for i, v in items[1:]:
                tables[side][rows[i].pos].append(Encoded(v0 ^ v,(1 << first) ^ (1 << i)))
    streams = [[Polynomial(b-a, table[b]) for a,b in zip(price,price[1:])]
               for price,table in zip(prices,tables)]
    return streams


def witness(n, raw, streams, i, j):
    basis = {}
    for stream, end in zip(streams, (i,j)):
        for batch in stream[:end]:
            for r in batch.rows:
                v = r.vector >> 1
                ids = r.support
                while v:
                    hi = v.bit_length()-1
                    if hi not in basis:
                        basis[hi] = v, ids
                        break
                    other, mask = basis[hi]
                    v ^= other
                    ids ^= mask
                if v or not ids:
                    continue
                members = []
                while ids:
                    low = ids & -ids
                    members.append(raw[low.bit_length()-1])
                    ids ^= low
                rhs = prod(r.rhs for r in members)
                y = isqrt(rhs)
                assert y*y == rhs
                x = prod(r.lhs for r in members) % n
                y %= n
                assert (x*x-y*y) % n == 0
                d, e = gcd(x-y,n), gcd(x+y,n)
                if 1 < d < n:
                    assert d*e == n
                    return dict(factor_hex=f'{d:x}', cofactor_hex=f'{e:x}', x_hex=f'{x:x}',
                                y_hex=f'{y:x}', selected=[r.name for r in members])
    raise AssertionError('productive character lacks an ordinary gcd witness')


def analyze(hn, labels, data, native, widths, end):
    n = int(hn,16)
    p,q = (int(labels[x],16) for x in ('p_hex','q_hex'))
    assert p*q == n
    raw = parse(n, p,q,data)
    prices = [sorted({0}|{r.pos for r in raw if r.side == s}|
                     {int(r[side]) for r in native}) for s,side in enumerate(SIDES)]
    pricep, pricem = prices
    native_cases = {(int(r['positive']),int(r['negative'])): bool(int(r['pooled'])) for r in native}
    native_prices = [sorted({int(r[s]) for r in native}) for s in SIDES]
    def baseline(i,j):
        a = native_prices[0][bisect.bisect_right(native_prices[0],pricep[i])-1]
        b = native_prices[1][bisect.bisect_right(native_prices[1],pricem[j])-1]
        return native_cases[a,b]
    prev = {(i,j):baseline(i,j) for i in range(len(pricep)) for j in range(len(pricem))}
    summaries, signatures, proofs = [], [], []
    for mode in MODES:
        streams = representations(raw, prices, mode)
        limits = list(thresholds(*streams))
        def success(i, j):
            return limits[i] is not None and j >= limits[i]
        pos = next(cost for i,cost in enumerate(pricep) if success(i,0))
        neg = next(cost for j,cost in enumerate(pricem) if success(0,j))
        corners, extras = [], []
        now = {}
        for i, a in enumerate(pricep):
            for j, b in enumerate(pricem):
                yes = success(i,j)
                now[i,j] = yes
                assert not prev[i,j] or yes, (hn,mode,i,j)
                if yes and not prev[i,j]:
                    extras.append((a+b,i,j))
                corner = yes and (i==0 or not success(i-1,j)) and (j==0 or not success(i,j-1))
                if corner:
                    corners.append((a+b,i,j))
                signatures.append(dict(n_hex=hn, bits=n.bit_length(), mode=mode,
                                  positive=a, negative=b, pooled=int(yes),
                                  separate=int(success(i,0) or success(0,j)), onset=int(corner),
                                  new_vs_previous=int(yes and not prev[i,j])))
        best = min(c[0] for c in corners)
        mix = [c for c in corners if c[1] and c[2]]
        equal = None
        separate = None
        assert widths[0] == widths[1]
        for cost in range(widths[0], min(end)+1,widths[0]):
            i,j = (bisect.bisect_right(arr,cost)-1 for arr in prices)
            if equal is None and success(i,j):
                equal = 2*cost
            if separate is None and (success(i,0) or success(0,j)):
                separate = 2*cost
        assert equal and separate
        # Every newly available onset gets an explicit ordinary, factor-free
        # square/gcd certificate, including both signs when genuinely required.
        for total,i,j in corners:
            if prev[i,j]:
                continue
            proof = witness(n, raw, streams,i,j)
            if i and j:
                assert {key[0] for key in proof['selected']} == {'n','p'}
            proofs.append(dict(n_hex=hn, mode=mode, positive=pricep[i],negative=pricem[j], **proof))
        summaries.append(dict(n_hex=hn, bits=n.bit_length(), mode=mode, positive=pos,negative=neg,
                  best_single=min(pos,neg), best_any=best, best_mixed_onset=min(c[0] for c in mix) if mix else None,
                  balanced_pooled=equal,balanced_separate=separate,mixed_onsets=len(mix),
                  new_rectangles=len(extras), new_onsets=sum(not prev[i,j] for _,i,j in corners)))
        prev = now
    return summaries,signatures,proofs


def main():
    data = collections.defaultdict(list)
    for r in read(HERE/'mixed_partial_rows.tsv.gz'):
        data[r['n_hex']].append(r)
    labels = {r['n_hex']:r for r in read(HERE.parent/'dyadic_family/signed_inputs.tsv')}
    native = collections.defaultdict(list)
    for r in read(HERE/'mixed_native_prefixes.tsv'):
        native[r['n_hex']].append(r)
    spans = collections.defaultdict(dict)
    for r in read(HERE/'mixed_native_streams.tsv'):
        spans[r['n_hex']][r['sign']] = r
    summaries, grid, witnesses = [], [], []
    for hn,rows in data.items():
        widths = [int(spans[hn][s]['half_width']) for s in SIDES]
        end = [int(spans[hn][s]['positions']) for s in SIDES]
        results, cases, proofs = analyze(hn, labels[hn], rows,native[hn],widths,end)
        summaries.extend(results)
        grid.extend(cases)
        witnesses.extend(proofs)
    write('mixed_partial_summary.tsv',summaries)
    write('mixed_partial_prefixes.tsv',grid)
    (HERE/'mixed_partial_witnesses.json').write_text(json.dumps(witnesses,indent=2,sort_keys=True)+'\n')
    for mode in MODES:
        filtered = [r for r in summaries if r['mode']==mode and r['bits']==96]
        print(mode, {k:sum(r[k] for r in filtered) for k in
                         ('positive','negative','best_single','best_any','balanced_pooled','balanced_separate',
                          'new_rectangles','new_onsets')}, 'strict_opt',sum(r['best_any']<r['best_single'] for r in filtered))


if __name__ == '__main__':
    main()
