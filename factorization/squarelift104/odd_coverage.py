"""Necessary local conditions for splitting a semiprime with clean odd roots of unity."""
import collections
import csv
import gzip
import math
import statistics
import sys
from fractions import Fraction
from pathlib import Path

TIFA = Path(__file__).resolve().parents[1] / 'tifa104'


def table(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt') as fp:
        return list(csv.DictReader(fp, delimiter='\t'))


def main():
    inputs = table(TIFA / 'root_product-inputs.tsv')
    degrees = [(3,), (5,), (7,), (3,5), (3,5,7), (3,5,7,11), (3,5,7,11,13)]
    records = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    records.writerow('hint degrees inputs ineligible eligible floor_us complete_baseline_us speed_ceiling equal_cost_dirichlet_density_miss'.split())
    for hint, source in [('general','root_product-default-cases.tsv.gz'), ('balanced','root_product-cases.tsv.gz')]:
        times = collections.defaultdict(list)
        for row in table(TIFA / source):
            if row['arm'] == 'root_power8':
                if row['fallback'] != '0': raise ValueError('unexpected fallback')
                times[row['seed'],row['id']].append(int(row['wall_ns']))
        if len(times)!=len(inputs) or any(len(arr)!=10 for arr in times.values()):
            raise ValueError('unexpected sample size')
        panel = []
        for row in inputs:
            p,q = (int(row[k],16) for k in ('p_hex','q_hex'))
            if p*q!=int(row['n_hex'],16) or min(p,q)<=13: raise ValueError('bad manifest')
            panel.append((p,q,statistics.median(times[row['seed'],row['id']])/1000))
        mean = statistics.mean(t for _,_,t in panel)
        for ds in degrees:
            miss = [t for p,q,t in panel if all((p-1)%d and (q-1)%d for d in ds)]
            floor = sum(miss) / len(panel)
            density = math.prod(Fraction(d-2,d-1)**2 for d in ds)
            records.writerow([hint,','.join(map(str,ds)),len(panel),len(miss),len(panel)-len(miss),
                              f'{floor:.6f}',f'{mean:.6f}',f'{mean/floor:.6f}' if floor else 'inf',str(density)])


if __name__=='__main__':
    main()
