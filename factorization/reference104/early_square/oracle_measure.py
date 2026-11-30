"""Three paired scalar rotations on five same-stream geometry fixtures with verified A4 endpoints."""
from collections import defaultdict
import json
from pathlib import Path
import random
from statistics import mean,median
import sys
from oracle_build import HERE,NATIVE,OUT,sha
from oracle_check import RUN,A4,read
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'sieve_norm')]
from sieve_norm.benchmark import timed_block
from wider_sign.study import save


def main():
    cases=read(HERE/'native-fixtures.tsv'); schema=['bids','deferred','oracle']
    mounts={'bids':NATIVE/'bids','deferred':NATIVE/'deferred','oracle':OUT/'oracle'}
    fixture_names=[r['n_hex'] for r in cases]
    pins={p.name:sha(p) for p in (HERE/'oracle_protocol.md',HERE/'oracle_check.json',
            HERE/'oracle-build.json',HERE/'native-fixtures.tsv',HERE/'deferred_supports.json.gz',
            Path(__file__),RUN,A4,HERE.parent/'sieve_norm/benchmark.py',HERE.parent/'wider_sign/study.py')}
    for arm,path in mounts.items():
        for p in path.glob('*.dylib'):pins[f'{arm}/{p.name}']=sha(p)
    destination=HERE/'oracle_pins.json'
    content=json.dumps(pins,indent=2,sort_keys=True)+'\n'
    if destination.exists() and destination.read_text()!=content:raise ValueError('frozen oracle pins differ')
    destination.write_text(content)
    scratch=OUT/'times';scratch.mkdir(exist_ok=True)
    scratch_pin=scratch/'pins.json'
    if scratch_pin.exists() and scratch_pin.read_text()!=content:raise ValueError('different scratch setup')
    scratch_pin.write_text(content)
    calls=[]; blocks=[]
    for rep in range(3):
        group=[dict(r,group='diagnostic',seed='native-fixture') for r in cases]
        random.Random(f'fixed-square-oracle/{rep}').shuffle(group)
        for arm in schema[rep:]+schema[:rep]:
            block=dict(repeat=rep,workers=1,arm=arm)
            cell=scratch/f'{rep}-{arm}.json'
            if not cell.exists():
                obs,receipt=timed_block(RUN,block,mounts[arm],'retained1',group)
                cell.write_text(json.dumps([obs,receipt]))
            obs,receipt=json.loads(cell.read_text())
            assert len(obs)==5 and receipt['status']=='0' and receipt['requested']==receipt['returned']==5
            calls+=obs; blocks.append(receipt)
        print('Completed paired rotation',rep+1,flush=True)
    assert len(calls)==45 and all(r['p_status']==r['q_status']=='2' for r in calls)
    save(HERE/'oracle_calls.tsv',list(calls[0]),calls); save(HERE/'oracle_blocks.tsv',list(blocks[0]),blocks)
    by=defaultdict(list)
    for r in calls:by[r['n_hex'],r['arm']].append(r)
    metrics=('wall_ns','factor_ns','a4_ns','cpu_ns'); summary=[]
    for bits,ns in [('all',fixture_names)]+[(r['bits'],[r['n_hex']]) for r in cases]:
        out=dict(bits=bits,inputs=len(ns))
        for arm in schema:
            for metric in metrics:
                vals=[]
                for n in ns:
                    assert [v['repeat'] for v in by[n,arm]]==[0,1,2]
                    vals.append(median(int(r[metric]) for r in by[n,arm]))
                out[arm+'_'+metric[:-3]+'_ms']=mean(vals)/1e6
        for a in ('bids','deferred'):
            out[a+'_over_oracle']=out[a+'_wall_ms']/out['oracle_wall_ms']
        summary.append(out)
    save(HERE/'oracle_summary.tsv',list(summary[0]),summary)
    print('All 45 requests and 90 factor checks passed.')

if __name__=='__main__':main()
