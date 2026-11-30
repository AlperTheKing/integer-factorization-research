"""Find the sparsest polynomial support on all affordable two-stream first-success corners."""
import argparse
import csv
import itertools
from pathlib import Path
import sys

from budget import archive
from frontier import encode, positions, read_trace, thresholds
from polynomial_support import affine_supports, bits, candidates, groups_cover, split


def truncate(family, budget):
    paid = 0
    for i, poly in enumerate(family):
        paid += poly[0]
        if paid > budget:
            return family[:i]
    return family


def minimum(n, p, q, sets):
    rows = []
    masks = []
    lengths = []
    names = []
    for rank, family in sets:
        for ordinal, poly in enumerate(family, 1):
            masks.append(((1<<len(poly.rows))-1) << len(rows))
            lengths.append(poly.length)
            names.extend(f'{rank}:{ordinal}:{r.index}' for r in poly.rows)
            rows.extend(poly.rows)
    first, null = affine_supports(rows)
    assert first is not None
    best = sum(lengths)+1
    for support in candidates(first,null):
        cost=groups_cover(support,masks,lengths)
        if cost<best:
            best=cost
            winning=support
    factor=split(n,rows,winning)
    assert factor in (p,q)
    return best, len(null)+1, factor, ','.join(names[i] for i in bits(winning))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('labels',type=Path)
    ap.add_argument('original_geometry',type=Path)
    ap.add_argument('rank_1_ledger',type=Path)
    ap.add_argument('other_streams',type=Path,nargs=3)
    a=ap.parse_args()
    raw=archive(a.original_geometry)
    with a.labels.open() as f:
        labels={r['n_hex']:(int(r['p_hex'],16),int(r['q_hex'],16))
                for r in csv.DictReader(f,delimiter='\t')}
    with a.rank_1_ledger.open() as f:
        records={r['n_hex']:r for r in csv.DictReader(f,delimiter='\t')}
    out=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    out.writerow('seed id bits n_hex original best_rank1 corners mixed_corners max_nullity productive_supports best_solo cheapest_mixed best best_prefix factor cofactor witness'.split())
    for bundle in itertools.zip_longest(*(read_trace(path) for path in a.other_streams)):
        assert None not in bundle and len({r[0] for r in bundle})==1
        key=bundle[0][0]
        hx=key[-1]
        rec=records.pop(hx)
        n=int(hx,16);p,q=labels[hx]
        budget=int(rec['original'])
        ranked=[raw[hx],*(stream[1] for stream in bundle)]
        fam=encode(n,p,q,[truncate(f,budget) for f in ranked])
        costs=list(map(positions,fam))
        seen=set()
        opts=[]
        count_supports=0
        max_dim=0
        for i,j in itertools.combinations(range(4),2):
            earlier=None
            for f,g in enumerate(thresholds(fam[i],fam[j])):
                if g is None or g==earlier:continue
                earlier=g
                if costs[i][f]+costs[j][g]>budget:continue
                cuts=[0]*4
                cuts[i],cuts[j]=f,g
                cuts=tuple(cuts)
                if cuts in seen:continue
                seen.add(cuts)
                m,d,factor,witness=minimum(n,p,q,[(i+1,fam[i][:f]),(j+1,fam[j][:g])])
                if cuts[0] and sum(bool(c) for c in cuts)==1:
                    assert m==int(rec['minimum'])
                opts.append((m,cuts,factor,witness))
                count_supports+=1<<(d-1)
                max_dim=max(max_dim,d)
        best,cuts,factor,witness=min(opts)
        solo=min(c for c,g,*_ in opts if sum(bool(v) for v in g)==1)
        mixed=[c for c,g,*_ in opts if sum(bool(v) for v in g)==2]
        out.writerow([*key,budget,rec['minimum'],len(seen),len(mixed),max_dim,count_supports,
                      solo,min(mixed,default='-'),best,','.join(map(str,cuts)),factor,n//factor,witness])
    assert not records


if __name__=='__main__':
    main()
