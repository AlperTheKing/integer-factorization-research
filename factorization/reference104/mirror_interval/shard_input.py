"""Export identical, signed, unpeeled rows for the matrix-only scalar and parallel timings."""
import argparse
from pathlib import Path
import subprocess
import tempfile
from bounded import read_rows, square_tail
from sign_check import signed_rows

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('sieve',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--holdout',type=Path,help='folder containing the separately captured fresh frames')
    args=ap.parse_args()
    if args.holdout:
        from fresh import load
        labels,cases,source=load(args.holdout)
    else:
        cases,labels,source=square_tail.load()
    with tempfile.TemporaryFile('w+') as trace,args.output.open('w') as out:
        subprocess.run([args.sieve.resolve()],input=source,text=True,stdout=trace,check=True)
        trace.seek(0)
        for n,rows in read_rows(trace,cases):
            halves=cases[n][3]
            slopes={}
            print('C',f'{n:x}',n.bit_length(),file=out)
            for pos,i,_,odd,bit in signed_rows(n,rows,halves,labels[n]):
                _,_,d,a,_,_=halves[i]
                group=slopes.setdefault(d*a,len(slopes))
                print('R',pos,group,bit,*(1 if p==-1 else p for p in odd),file=out)
            print('E',file=out)
if __name__=='__main__':
    main()
