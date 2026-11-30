"""Prospective score and performance comparison for periodic in-place SIQS initialization."""
import argparse
from collections import Counter
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
from unittest.mock import patch

import bench
from ext_study import payload
from fill_runs_study import certify_panel, verify_output
from joint_holdout import GRID_SHA
from memory import run as peak_rss
from tune_study import measure, medians, paired

HERE = Path(__file__).resolve().parent
SEEDS = {'a': (501307, 501311), 'b': (501317, 501341)}
MODES = ('stock', 'combined', 'reset', 'period')
HINTS = ('default', 'balanced')
FIELDS = 'panel hint round slot arm seed id bits fallback wall_ns cpu_ns'.split()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step',choices=('freeze','trace','measure','summary','memory'))
    for name in ('build', 'grid', 'pari', 'prefix'):
        parser.add_argument(name,type=lambda p:Path(p).resolve())
    a=parser.parse_args()
    def output(name):
        return Path(str(a.prefix)+'-'+name)
    def exe(mode,hint):
        return a.build/f'{mode}-{hint}'
    assert a.grid.name=='siqs.tuning' and bench.sha(a.grid)==GRID_SHA
    files = [Path(__file__),HERE/'period_fill_build.py',HERE/'period_fill.rs',HERE/'bench.py',
             HERE/'tune_study.py',HERE/'fill_runs_study.py']
    binaries=[exe(m,h) for m in MODES for h in HINTS]+[exe('checked','balanced')]
    freeze=dict(seeds={k:list(v) for k,v in SEEDS.items()},mode=MODES,hints=HINTS,
                prefix_period_maximum='floor(physical width/4)',additional_table_bytes=0,
                primary='combined/period, complete general-hint calls on each panel',
                secondary='balanced, without scatter vs exclusive reset, stock, RSS and exact signed score bytes',
                orders='four rotations and reversals at each hint, reverse panel order',
                sources={p.name:bench.sha(p) for p in files},binaries={p.name:bench.sha(p) for p in binaries},
                grid=GRID_SHA,pari=bench.sha(a.pari))
    if a.step=='freeze':
        with output('freeze.json').open('x') as f:
            json.dump(freeze,f,indent=2)
            f.write('\n')
        for name,seeds in SEEDS.items():
            certify_panel(a,output(name+'-inputs.tsv'),seeds,'period_fill-'+name+'-inputs.tsv')
        return
    assert json.loads(output('freeze.json').read_text())==json.loads(json.dumps(freeze))
    panels={k:bench.read_panel(output(k+'-inputs.tsv')) for k in SEEDS}
    assert len({r['n_hex'] for rows in panels.values() for r in rows})==264
    env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(a.grid.parent))
    if a.step=='trace':
        hist=Counter()
        for panel,rows in panels.items():
            run=subprocess.run([exe('checked','balanced')],input=payload(rows).encode(),env=env,
                               capture_output=True,check=True)
            verify_output(rows,run)
            pending=None
            for line in run.stderr.decode().splitlines():
                tag,*values=line.split()
                if tag=='PERIOD':
                    assert pending is None
                    sign,width,first,count,period=map(int,values)
                    pending=(panel,sign,width,first,count,period)
                elif tag=='MATCH':
                    assert pending and tuple(map(int,values))==pending[1:3]
                    hist[pending]+=1
                    pending=None
                elif tag=='NATIVE':
                    assert pending is None
                    sign,width=map(int,values)
                    hist[(panel,sign,width,0,-1,0)]+=1
                else:
                    raise ValueError(line)
            assert pending is None
        bench.write_table(output('oracle.tsv'),'panel sign width first_prime scored_primes period halves',
                          [(*k,n) for k,n in sorted(hist.items())])
    elif a.step=='measure':
        all_cases,all_runs=[],[]
        for panel,rows in panels.items():
            order=MODES if panel=='a' else MODES[::-1]
            for hint in HINTS if panel=='a' else HINTS[::-1]:
                cases,runs=measure(rows,{m:(exe(m,hint),a.grid) for m in order},hint)
                assert all(r[-3]==0 for r in cases)
                all_cases.extend((panel,*r) for r in cases)
                all_runs.extend((panel,*r) for r in runs)
        with gzip.open(output('cases.tsv.gz'),'xt') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow(FIELDS)
            w.writerows(all_cases)
        bench.write_table(output('runs.tsv'),'panel hint round slot arm verified fallbacks process_ns',all_runs)
    elif a.step=='summary':
        with gzip.open(output('cases.tsv.gz'),'rt') as f:
            raw=list(csv.DictReader(f,delimiter='\t'))
        assert len(raw)==16896
        summary=[]
        for panel in panels:
            for hint in HINTS:
                selected=[r for r in raw if r['hint']==hint and r['panel']==panel]
                vectors=[(hint,r['round'],r['slot'],r['arm'],r['seed'],r['id'],int(r['bits']),int(r['fallback']),
                          int(r['wall_ns']),int(r['cpu_ns'])) for r in selected]
                vals=medians(vectors)
                for x,y in [('combined','period'),('combined','reset'),('reset','period'),('stock','period'),('stock','combined')]:
                    summary.extend(paired(panel,hint,x,y,vals))
        bench.write_table(output('summary.tsv'),'panel hint bits n reference candidate ref_us candidate_us ratio lo95 hi95 wins',summary)
    else:
        result=[]
        with patch.dict(os.environ,env):
            for hint in HINTS:
                rows=panels['a']
                data=payload(rows).encode()
                for rep in range(4):
                    for m in MODES[rep:]+MODES[:rep]:
                        result.append((hint,rep,m,len(rows),peak_rss(exe(m,hint),data,rows)))
        bench.write_table(output('rss.tsv'),'hint rep arm n peak_bytes',result)


if __name__=='__main__':
    main()
