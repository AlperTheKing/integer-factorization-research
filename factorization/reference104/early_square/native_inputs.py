"""Disjoint small reproducible mathematical fixtures, independent of the timed panel."""
import csv
from pathlib import Path
import random
import sys
from early_build import HERE
sys.path.insert(0,str(HERE.parent))
from mainline_moment.panel import Cert, PARI, draw_candidate_prime


def main():
    cert=Cert(PARI)
    samples=[]
    for bits in (198,202,204,206,212):
        rng=random.Random(f'batch-square-qa/1790407/{bits}')
        while True:
            p,q=sorted(draw_candidate_prime(bits//2,rng) for _ in range(2))
            if p!=q and (p*q).bit_length()==bits:
                break
        assert cert.prime(p) and cert.prime(q)
        samples.append(dict(bits=bits,n_hex=f'{p*q:x}',p_hex=f'{p:x}',q_hex=f'{q:x}'))
    with (HERE/'native-fixtures.tsv').open('w') as f:
        w=csv.DictWriter(f,list(samples[0]),delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(samples)


if __name__=='__main__':
    main()
