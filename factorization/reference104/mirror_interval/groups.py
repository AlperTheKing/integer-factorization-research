"""Measure which quadratic-sieve intervals must exchange odd outside prime labels."""
import argparse
import csv
from itertools import accumulate
from bisect import bisect_left
from pathlib import Path
import subprocess
import tempfile
from bounded import read_rows, first_split, peel, square_tail


def grouping(name, i, frame):
    sign, width, d, a, b, c = frame
    if name == 'half':
        return i
    if name == 'polynomial':
        return (d,a,b,c)
    if name == 'slope':
        return d*a
    if name == 'global':
        return 0
    raise ValueError(name)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('sieve',type=Path)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    cases,labels,frames=square_tail.load()
    args.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryFile('w+') as stream,(args.output/'groups.tsv').open('w') as out,(args.output/'groups_witnesses.tsv').open('w') as proof:
        subprocess.run([args.sieve.resolve()],input=frames,stdout=stream,text=True,check=True)
        stream.seek(0)
        w=csv.writer(out,delimiter='\t',lineterminator='\n')
        cert=csv.writer(proof,delimiter='\t',lineterminator='\n')
        w.writerow('n_hex bits policy groups rows core nullity first factor_hex'.split())
        cert.writerow('n_hex policy positions factor_hex'.split())
        for n,rows in read_rows(stream,cases):
            _,primes,_,halves=cases[n]
            edges=list(accumulate(f[1] for f in halves))
            base=set(primes) | {-1}
            width=halves[0][1]
            assert all(f[1]==width for f in halves)
            for name in ('half','polynomial','slope','global'):
                frame_groups=[grouping(name,i,f) for i,f in enumerate(halves)]
                ids={g:i for i,g in enumerate(dict.fromkeys(frame_groups))}
                grouped=[]
                for pos,_,odd in rows:
                    group=ids[frame_groups[bisect_left(edges,pos)]]
                    # 2^17 exceeds every tested prime, so distinct (group,p)
                    # labels above W never collide with native or shared labels.
                    labels_by_group=tuple(p+(group<<17) if p>width else p for p in odd)
                    grouped.append((pos,0,labels_by_group))
                core=peel(grouped,base)
                depth,first,factor,slots=first_split(n,core,halves)
                if first:
                    assert factor in labels[n]
                    cert.writerow([f'{n:x}',name,','.join(map(str,slots)),f'{factor:x}'])
                w.writerow([f'{n:x}',n.bit_length(),name,len(ids),len(rows),len(core),depth,first,f'{factor:x}' if first else '-'])
if __name__=='__main__':
    main()
