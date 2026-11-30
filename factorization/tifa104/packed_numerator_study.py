"""Paired factorial experiment for X and Y grouping on two prospective panels."""
import argparse
import collections
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import bench
from ext_study import payload
from fill_runs_study import batch_measure,certify_panel,verify_output
from joint_holdout import GRID_SHA
from tune_study import measure,medians,paired

HERE=Path(__file__).resolve().parent
PANELS={'a':(484411,484427),'b':(484433,484447)}
ARMS=('base','x','y','xy')
HINTS=('default','balanced')
PAIRS=(('base','x'),('y','xy'),('base','xy'),('base','y'),('x','xy'),('y','x'))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['freeze','measure','summary','check','parallel','stock'])
    for k in ('build','stock_services','grid','pari','prefix'):
        cli.add_argument(k,type=lambda v:Path(v).resolve())
    cli.add_argument('--winner',choices=['x','xy'])
    cli.add_argument('--hint',choices=HINTS)
    a=cli.parse_args()
    def result(s):return Path(f'{a.prefix}-{s}')
    def exe(name,hint):
        if name=='stock':return a.stock_services/f'stock052-{hint}'
        return a.build/f'{name}-{hint}'
    files=[Path(__file__),HERE/'packed_numerator.rs',HERE/'packed_numerator_build.py',
           HERE/'packed_numerator_bridge.c',HERE/'packed_numerator_test.c',
           HERE/'packed_extract_build.py',HERE/'packed_extract.rs',HERE/'tune_study.py',
           HERE/'bench.py',HERE/'fill_runs_study.py']
    dataset=dict(seeds={k:list(v) for k,v in PANELS.items()},panels_disjoint=True,
        arms=list(ARMS),policies=list(HINTS),rounds='four rotations plus the four reversals per arm/panel/hint',
        primary='X over base and XY over Y at 72-104 on both panels for each separately fixed hint',
        secondary='other paired factorial contrasts, per-input medians and paired stratified 95% input bootstrap',
        conditional='a candidate beating both base and Y with lower 95% ratio >1 on both independent panels in the same hint is checked for 1/6-worker batch throughput and directly against matched stock in that hint; prefer XY if both pass',
        binaries={exe(k,h).name:bench.sha(exe(k,h)) for h in HINTS for k in [*ARMS,'stock']},
        source={p.name:bench.sha(p) for p in files},grid=bench.sha(a.grid),pari=bench.sha(a.pari))
    assert a.grid.name=='siqs.tuning' and dataset['grid']==GRID_SHA
    if a.action=='freeze':
        with result('freeze.json').open('x') as f:json.dump(dataset,f,indent=2);f.write('\n')
        for key,seeds in PANELS.items():
            certify_panel(a,result(key+'-inputs.tsv'),seeds,'packed_numerator-'+key+'-inputs.tsv')
        return
    assert json.loads(result('freeze.json').read_text())==dataset
    panels={k:bench.read_panel(result(k+'-inputs.tsv')) for k in PANELS}
    assert len({r['n_hex'] for p in panels.values() for r in p})==264
    env=dict(os.environ,TIFA_TUNING_DIR=str(a.grid.parent),OMP_NUM_THREADS='1')
    if a.action=='measure':
        calls=[];totals=[]
        for key,rows in panels.items():
            for hint in HINTS if key=='a' else reversed(HINTS):
                order=ARMS if key=='a' else ARMS[::-1]
                obs,runs=measure(rows,{k:(exe(k,hint),a.grid) for k in order},hint)
                calls.extend((key,*r) for r in obs);totals.extend((key,*r) for r in runs)
        assert len(calls)==16896 and all(int(r[-2])==0 for r in totals)
        with gzip.open(result('cases.tsv.gz'),'xt') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow('panel hint round slot arm seed id bits fallback wall_ns cpu_ns'.split());w.writerows(calls)
        bench.write_table(result('runs.tsv'),'panel hint round slot arm verified fallback process_wall_ns',totals)
    if a.action=='summary':
        with gzip.open(result('cases.tsv.gz'),'rt') as f: r=list(csv.DictReader(f,delimiter='\t'))
        summary=[]
        for key in PANELS:
            for hint in HINTS:
                local=[v for v in r if v['panel']==key and v['hint']==hint]
                assert len(local)==4224
                vals=medians([(hint,v['round'],v['slot'],v['arm'],v['seed'],v['id'],int(v['bits']),
                               int(v['fallback']),int(v['wall_ns']),int(v['cpu_ns'])) for v in local])
                for x,y in PAIRS: summary.extend(paired(key,hint,x,y,vals))
        bench.write_table(result('summary.tsv'),'panel hint bits n reference arm reference_us arm_us ratio lo95 hi95 wins',summary)
    if a.action=='check':
        events=[]
        for key,rows in panels.items():
            for hint in HINTS:
                first=None
                for arm in ('x','xy'):
                    ans=subprocess.run([a.build/f'check-{arm}-{hint}'],input=payload(rows).encode(),capture_output=True,env=env,check=True)
                    verify_output(rows,ans)
                    trace=[]
                    for line in ans.stderr.decode().splitlines():
                        marker,n,terms,big,negative,now=line.split()
                        assert marker=='PNX'
                        trace.append((n,int(terms),int(big),int(negative),int(now)))
                    if first is None:first=trace
                    else:assert trace==first
                events.extend((key,hint,i,*r) for i,r in enumerate(first))
        bench.write_table(result('events.tsv'),'panel hint trial n_hex native_kx large neg_small packed_kx',events)
    if a.action in ('parallel','stock'):
        assert a.winner and a.hint
        candidates=['stock','base','y',a.winner] if a.action=='parallel' else ['stock',a.winner]
        outputs=[]
        for key,rows in panels.items():
            if a.action=='parallel':
                obs=batch_measure(rows,{k:exe(k,a.hint) for k in candidates},env)
                outputs.extend((key,a.hint,*r) for r in obs)
            else:
                obs,_=measure(rows,{k:(exe(k,a.hint),a.grid) for k in candidates},a.hint)
                assert all(r[7]==0 for r in obs)
                outputs.extend(paired(key,a.hint,'stock',a.winner,medians(obs)))
        if a.action=='parallel':
            header='panel hint round slot arm workers verified elapsed_ns'
        else:header='panel hint bits n reference arm reference_us arm_us ratio lo95 hi95 wins'
        bench.write_table(result(a.action+'-'+a.hint+'.tsv'),header,outputs)


if __name__=='__main__':
    main()
