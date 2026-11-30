"""A causal eight-polynomial geometry or pilot order with censoring bounds."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path
import sys
from budget import archive
from frontier import encode
from polynomial_support import geometry_score,insert


def replay(n, raw, polys, pilot):
    basis = {}
    paid = 0
    for start in range(0,len(polys),8):
        block=polys[start:start+8]
        L=block[0].length
        assert all(g.length==L for g in block)
        before=paid
        missing=8-len(block)
        head=L//8 if pilot else 0
        scores=[]
        for j,g in enumerate(block):
            if pilot:
                retained=[r for r in g.rows if r.index<head]
                scores.append(-Fraction(len(retained),head))
                for r in retained:
                    insert(basis,r.vector)
                paid+=head
                if 0 in basis:
                    return paid,paid,start+8,missing
            else:
                scores.append(geometry_score(raw[start+j],n))
        for j in sorted(range(len(block)),key=scores.__getitem__):
            for r in block[j].rows:
                if r.index>=head:
                    insert(basis,r.vector)
            paid+=L-head
            if 0 in basis:
                if not missing:
                    return paid,paid,start+8,0
                lower=before+(len(block)*head+head if pilot else L)
                return lower,paid+missing*L,start+8,missing
    raise ValueError('full native horizon lacks factor')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('labels','original_geometry','ledger'):p.add_argument(k,type=Path)
    a=p.parse_args()
    with a.labels.open() as f:
        labels={r['n_hex']:(int(r['p_hex'],16),int(r['q_hex'],16))
                for r in csv.DictReader(f,delimiter='\t')}
    raw=archive(a.original_geometry)
    w=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    w.writerow('seed id bits n_hex reference mode min_positions max_positions generated_horizon unavailable_polys'.split())
    with a.ledger.open() as f:
        for r in csv.DictReader(f,delimiter='\t'):
            hx=r['n_hex'];n=int(hx,16);p,q=labels[hx]
            # Witness in the first ordinary productive polynomial bounds the final batch.
            available=raw[hx][:((int(r['polys'])+7)//8)*8]
            assert len({g[0] for g in raw[hx]})==1
            family,=encode(n,p,q,[available])
            for pilot in (False,True):
                w.writerow([r['seed'],r['id'],r['bits'],hx,r['original'],
                            'pilot' if pilot else 'geometry',*replay(n,available,family,pilot)])


if __name__=='__main__':
    main()
