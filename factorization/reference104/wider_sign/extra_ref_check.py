"""Verify Yamaquasi native SIQS and Auto against independent certified smoke labels."""
import argparse
import csv
import os
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('providers',type=Path)
    parser.add_argument('runner',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--a4',type=Path,default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    args=parser.parse_args()
    with (HERE/'providers-audit.tsv').open() as stream:
        rows=list({r['n_hex']:r for r in csv.DictReader(stream,delimiter='\t')}.values())
    with args.out.open('w') as stream:
        out=csv.writer(stream,delimiter='\t',lineterminator='\n')
        out.writerow('method bits n_hex p_hex q_hex p_a4 q_a4'.split())
        for name,provider in [('siqs',args.providers),('auto',args.providers/'auto')]:
            env=dict(os.environ,PAIRPROOF_REFERENCES=str(provider.resolve()),
                     A4PAIR_LIB=str(args.a4.resolve()),OMP_NUM_THREADS='1')
            command=[args.runner.resolve(),'retained1']
            for row in rows:
                run=subprocess.run(command,text=True,input=row['n_hex']+'\n',env=env,
                                   capture_output=True,timeout=90,check=True)
                arm,n,p,q,wall,cpu,pv,qv=run.stdout.split()
                assert arm=='retained1' and [n,p,q]==[row['n_hex'],row['p_hex'],row['q_hex']]
                assert int(p,16)*int(q,16)==int(n,16) and {pv,qv}<={'1','2'}
                out.writerow([name,row['bits'],n,p,q,pv,qv])
                stream.flush()


if __name__=='__main__':
    main()
