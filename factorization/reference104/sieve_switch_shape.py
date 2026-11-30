"""Matched sensitivity test of unconditional SIQS-first on hidden factor-size mixtures."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import random
import shutil
import statistics
import subprocess
import os
from hybrid_range_study import bench, table, write
from joint_holdout import GRID_SHA


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('build','inputs','grid','out'):
        ap.add_argument(key,type=lambda s:Path(s).resolve())
    a=ap.parse_args()
    assert bench.sha(a.grid)==GRID_SHA
    targets=[r for r in table(a.inputs) if r['panel']=='holdout']
    assert len(targets)==len({r['n_hex'] for r in targets})==96
    assert all(int(r['p_hex'],16)*int(r['q_hex'],16)==int(r['n_hex'],16) for r in targets)
    raw=[]
    for w in (96,112,128):
        items=[r for r in targets if int(r['bits'])==w]
        assert len(items)==32
        env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(a.grid.parent if w==96 else a.build/'empty'))
        for i in range(6):
            order=['general','sieve'] if i%2==0 else ['sieve','general']
            q=items[:]
            random.Random(773113+i).shuffle(q)
            for arm in order:
                data=''.join(r['n_hex']+'\n' for r in q)
                ret=subprocess.run([a.build/'runner',a.build,arm,a.build/'direct.cfg'],env=env,
                                   input=data,text=True,capture_output=True,check=True,timeout=30)
                for line,r in zip(ret.stdout.splitlines(),q,strict=True):
                    n,e,p,c,fb,ns=line.split()
                    assert (n,e,p,c,fb)==(r['n_hex'],arm,r['p_hex'],r['q_hex'],'0')
                    raw.append(dict(bits=w,shape=r['shape'],n_hex=n,rep=i,arm=arm,wall_ns=int(ns)))
    write(a.out/'sieve_switch-shape-calls.tsv.gz',raw)
    cells=defaultdict(list)
    for r in raw:cells[r['bits'],r['shape'],r['n_hex'],r['arm']].append(r['wall_ns'])
    med={k:statistics.median(v)/1000 for k,v in cells.items()}
    result=[]
    for w,s in sorted({(w,s) for w,s,n,e in med}):
        vals=[(t,med[w,s,n,'sieve']) for (b,shape,n,e),t in med.items() if (b,shape,e)==(w,s,'general')]
        assert len(vals)==8
        base,sieve=map(statistics.mean,zip(*vals))
        result.append(dict(bits=w,shape=s,n=8,general_us=round(base,3),sieve_us=round(sieve,3),
                           general_div_sieve=round(base/sieve,5)))
    write(a.out/'sieve_switch-shape-summary.tsv',result)

if __name__=='__main__': main()
