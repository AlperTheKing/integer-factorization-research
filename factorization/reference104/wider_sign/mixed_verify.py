"""Check all native productivity decisions using the archived CRT prefix oracle."""
import collections
import csv
import gzip
import itertools
import json
import sys
from math import gcd, isqrt, prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'multimult104'))
from frontier import Polynomial, encode_row, signature, thresholds


def read(path):
    with (gzip.open(path,'rt') if path.suffix == '.gz' else path.open()) as src:
        return list(csv.DictReader(src, delimiter='\t'))


def main():
    labels = {r['n_hex']:r for r in read(HERE.parent/'dyadic_family/signed_inputs.tsv')}
    source = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in read(HERE/'mixed_native_rows.tsv.gz'):
        source[r['n_hex']][r['sign']].append(r)
    cases = collections.defaultdict(list)
    for r in read(HERE/'mixed_native_prefixes.tsv'):
        cases[r['n_hex']].append(r)
    checked = 0
    for hn, sides in source.items():
        label = labels[hn]
        first, second = (int(label[k], 16) for k in ('p_hex', 'q_hex'))
        assert first*second == int(hn, 16)
        signp, signq = signature(first), signature(second)
        columns = {-1:1}
        streams, costs = [], []
        for side in ('positive', 'negative'):
            batches = []
            prices = [0]
            for endpoint, raw in itertools.groupby(sides[side], lambda r: int(r['positions'])):
                batch = []
                for r in raw:
                    y, rhs = int(r['u_hex'], 16), int(r['value'])
                    pf = [(int(p), int(e)) for p, e in (s.split(':') for s in r['factors'].split(',') if s)]
                    assert prod(p**e for p,e in pf) == rhs
                    row = encode_row(y, rhs, int(r['seq']), [(p,e) for p,e in pf if p>0], signp, signq, columns)
                    batch.append(row)
                batches.append(Polynomial(endpoint-prices[-1], batch))
                prices.append(endpoint)
            costs.append(prices)
            streams.append(batches)
        limits = list(thresholds(*streams))
        for r in cases[hn]:
            i = costs[0].index(int(r['positive']))
            j = costs[1].index(int(r['negative']))
            assert (limits[i] is not None and j >= limits[i]) == bool(int(r['pooled']))
            checked += 1
    proofs = json.loads((HERE/'mixed_native_witnesses.json').read_text())
    for w in proofs:
        hn = w['n_hex']
        n = int(hn, 16)
        chosen = []
        for name in w['selected']:
            sign = {'p':'positive', 'n':'negative'}[name[0]]
            r = source[hn][sign][int(name[1:])-1]
            assert int(r['positions']) <= w[sign]
            chosen.append(r)
        assert len(chosen) == len(set(w['selected']))
        rhs = prod(int(r['value']) for r in chosen)
        x = prod(int(r['u_hex'],16) for r in chosen) % n
        y = isqrt(rhs) % n
        assert isqrt(rhs)**2 == rhs and x == int(w['x_hex'],16) and y == int(w['y_hex'],16)
        assert gcd(x-y,n) == int(w['factor_hex'],16) and gcd(x+y,n) == int(w['cofactor_hex'],16)
    print(f'{checked} native prefix decisions matched CRT oracle, {len(proofs)} exact gcd witnesses matched.')


if __name__ == '__main__':
    main()
