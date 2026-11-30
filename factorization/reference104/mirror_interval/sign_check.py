"""Check complete bounded/grouped ranks by CRT signs without reconstructing witnesses."""
from bisect import bisect_left
import csv
from itertools import accumulate
from math import isqrt, prod
from pathlib import Path
import subprocess
import sys
import tempfile
from bounded import coordinates, read_rows, square_tail, TIFA
from groups import grouping
sys.path.insert(0,str(TIFA.parent/'subsum104'))
from unrestricted_oracle import signature


def check_basis(source):
    ids, basis = {}, {}
    depth = first = 0
    for pos, bit, columns in source:
        mask = bit + sum(1 << ids.setdefault(col,len(ids)+1) for col in columns)
        while mask>1:
            pivot=mask.bit_length()-1
            if pivot not in basis:
                basis[pivot]=mask
                break
            mask ^= basis[pivot]
        if mask<=1:
            depth+=1
            if mask and not first: first=pos
    return depth, first


def load_ledger(path, fields):
    with path.open() as stream:
        return {(int(r['n_hex'],16),*(r[f] for f in fields)): (int(r['nullity']),int(r['first']))
                for r in csv.DictReader(stream,delimiter='\t')}


def signed_rows(n, rows, halves, pair):
    ends=list(accumulate(f[1] for f in halves))
    left,right=map(signature,pair)
    for pos,local,odd in rows:
        u,v=coordinates(halves,pos)
        negative=-1 in odd
        factors=tuple((p,1) for p in odd if p>0)
        square,rem=divmod(abs(v),prod(p for p,_ in factors))
        t=isqrt(square)
        assert not rem and t*t==square
        y=(u*pow(t,-1,n))%n
        bit=left(y,negative,factors)^right(y,negative,factors)
        yield pos, bisect_left(ends,pos), local, odd, bit


def main():
    binary,folder=map(Path,sys.argv[1:])
    expected=load_ledger(folder/'bounded.tsv',('bound','half_local'))
    groups=load_ledger(folder/'groups.tsv',('policy',))
    cases,labels,frames=square_tail.load()
    with tempfile.TemporaryFile('w+') as trace:
        subprocess.run([binary.resolve()],input=frames,text=True,stdout=trace,check=True)
        trace.seek(0)
        for n, rows in read_rows(trace,cases):
            halves=cases[n][3]
            width=halves[0][1]
            stream=list(signed_rows(n, rows, halves, labels[n]))
            for limit,local in ((16384,0),(131071,0),(131071,1)):
                actual=check_basis((p,bit,odd) for p,_,allowed,odd,bit in stream
                                   if (not local or allowed) and max(odd,default=0)<=limit)
                assert actual==expected.pop((n,str(limit),str(local)))
            for mode in ('half','polynomial','slope','global'):
                ids=[grouping(mode,i,f) for i,f in enumerate(halves)]
                actual=check_basis((p,bit,[(ids[i],q) if q>width else q for q in odd])
                                   for p,i,_,odd,bit in stream)
                assert actual==groups.pop((n,mode))
    assert not expected and not groups
    print('All 112 bounded and grouped ranks and first productive positions match the CRT signs.')
if __name__=='__main__':
    main()
