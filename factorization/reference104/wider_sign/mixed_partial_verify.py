"""Verify the four raw-partial models without factor labels or residual-block compression."""
import collections
import json
from math import gcd, isqrt, prod
from pathlib import Path
from mixed_analyze import HERE, read, write

MODE_NAMES = ('private','shared','linked','factored')


def items(text):
    return tuple((int(p), int(e)) for p,e in (s.split(':') for s in text.split(',') if s))


def parity(columns, labels):
    v = 0
    for k, e in labels:
        if e % 2:
            v ^= 1 << columns.setdefault(k,len(columns))
    return v


def square_class(n, records, support):
    rows = []
    while support:
        low = support & -support
        rows.append(records[low.bit_length()-1])
        support ^= low
    rhs = prod(r[1] for r in rows)
    root = isqrt(rhs)
    assert root*root == rhs
    x = prod(r[0] for r in rows) % n
    assert (x*x-rhs) % n == 0
    return 1 < gcd(x-root,n) < n


def characteristic(hn, data):
    # On a basis of ordinary raw parity dependencies compute the CRT-mixed
    # sign class by actual integer squares and gcds. Give independent source
    # rows grade 0. This extends the kernel character to all row selections.
    n = int(hn,16)
    cols, basis, records, grade = {}, {}, [], []
    dependent = productive = 0
    for i, r in enumerate(data):
        u, value = int(r['u_hex'],16), int(r['value'])
        assert gcd(n,u) == 1 and (u*u-value) % n == 0
        records.append((u,value))
        v = parity(cols,items(r['factors']))
        bits = 1 << i
        while v:
            top = v.bit_length()-1
            if top not in basis:
                basis[top] = v,bits
                break
            w,tag = basis[top]
            v ^= w
            bits ^= tag
        c = False
        if not v:
            dependent += 1
            c = square_class(n,records,bits)
            productive += c
        grade.append(int(c))
    return grade,dependent,productive


def independent(hn, data, decisions):
    grade, deps, gd = characteristic(hn,data)
    tests = 0
    for mode in MODE_NAMES:
        rows = [[],[]]
        columns = {}
        for g, r in zip(grade,data):
            side = int(r['sign']=='negative')
            L = int(r['residual'])
            terms = list(items(r['base_factors']))
            tail = items(r['residual_factors'])
            if mode == 'factored' or (mode == 'linked' and tail == ((L,1),)):
                terms.extend(tail)
            elif L>1:
                token = (side,L) if mode=='private' else ('whole',L)
                terms.append((token,1))
            vector = (parity(columns,terms) << 1) | g
            rows[side].append((int(r['positions']),vector))
        def direct(a,b):
            basis = {}
            for packet, budget in zip(rows,(a,b)):
                for price,v in packet:
                    if price > budget:
                        break
                    while v > 1:
                        high = v.bit_length()-1
                        if high not in basis:
                            basis[high] = v
                            break
                        v ^= basis[high]
                    if v == 1:
                        return True
            return False
        grouped = collections.defaultdict(list)
        for d in decisions:
            if d['mode'] == mode:
                grouped[int(d['positive'])].append((int(d['negative']),bool(int(d['pooled']))))
        for a, pairs in grouped.items():
            pairs.sort()
            expected = [yes for _,yes in pairs]
            assert expected == sorted(expected)
            negatives = [b for b,yes in pairs if not yes]
            positives = [b for b,yes in pairs if yes]
            if negatives:
                assert not direct(a, max(negatives)), (hn,mode,a,max(negatives))
                tests += 1
            if positives:
                assert direct(a, min(positives)), (hn,mode,a,min(positives))
                tests += 1
    return dict(n_hex=hn, bits=int(hn,16).bit_length(), raw_rows=len(data),
                ordinary_nullity=deps, productive_basis_vectors=gd, independently_checked_boundaries=tests,
                covered_decisions=len(decisions))


def main():
    records = collections.defaultdict(list)
    index = {}
    for r in read(HERE/'mixed_partial_rows.tsv.gz'):
        records[r['n_hex']].append(r)
        index[r['n_hex'],r['sign'][0]+r['seq']] = r
    cases = collections.defaultdict(list)
    for d in read(HERE/'mixed_partial_prefixes.tsv'):
        cases[d['n_hex']].append(d)
    report = [independent(hn, rows, cases[hn]) for hn,rows in records.items()]
    proofs = json.loads((HERE/'mixed_partial_witnesses.json').read_text())
    for w in proofs:
        hn = w['n_hex']
        n = int(hn,16)
        rows = [index[hn,k] for k in w['selected']]
        assert len(rows) == len(set(w['selected']))
        assert all(int(r['positions']) <= w[r['sign']] for r in rows)
        rhs = prod(int(r['value']) for r in rows)
        x, y = prod(int(r['u_hex'],16) for r in rows) % n,isqrt(rhs) % n
        assert isqrt(rhs)**2 == rhs and x == int(w['x_hex'],16) and y == int(w['y_hex'],16)
        assert (gcd(x-y,n),gcd(x+y,n)) == (int(w['factor_hex'],16),int(w['cofactor_hex'],16))
    write('mixed_partial_checks.tsv',report)
    print('inputs', len(report), 'independent threshold boundary checks',
          sum(r['independently_checked_boundaries'] for r in report),
          'covered decisions', sum(r['covered_decisions'] for r in report), 'witnesses',len(proofs))


if __name__ == '__main__':
    main()
