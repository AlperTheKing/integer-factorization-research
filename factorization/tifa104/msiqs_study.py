"""Four-arm scalar comparison on the previously certified joint 80-input panel."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import random
import statistics
import bench
from joint_holdout import ARCHIVED_PANEL, GROUPS, GRID_SHA
from msiqs_build import PIN
import tune_study

HERE=Path(__file__).resolve().parent
ARMS=('stock','joint','tiny','gmp')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in (*ARMS,'grid','prefix'):
        parser.add_argument(name,type=Path)
    a=parser.parse_args()
    out=lambda suffix: Path(str(a.prefix)+'-'+suffix)
    programs={k:getattr(a,k).resolve() for k in ARMS}
    grid=a.grid.resolve()
    if grid.name!='siqs.tuning' or bench.sha(grid)!=GRID_SHA:
        raise ValueError('expected native official TIFA grid')
    joint_freeze=json.loads((HERE/'joint_holdout-freeze.json').read_text())
    pins={k:bench.sha(p) for k,p in programs.items()}
    if any(pins[k]!=joint_freeze['engine_sha256'][k] for k in ('stock','joint')):
        raise ValueError('incorrect TIFA controls')
    with ARCHIVED_PANEL.open() as f:
        panel=list(csv.DictReader(f,delimiter='\t'))
    with out('freeze.json').open('x') as f:
        json.dump(dict(programs=pins, panel_sha256=bench.sha(ARCHIVED_PANEL), grid_sha256=GRID_SHA,
            msiqs_revision=PIN, harness_sha256=bench.sha(Path(__file__)),
            measurement_sha256=bench.sha(Path(tune_study.__file__)),
            comparisons='stock, TinySIQS128 and embedded GMP SIQS divided by joint; per group and width',
            order='four rotations and their reversals; each occupies each slot twice',
            summary='mean over inputs of within-input eight-pass wall median; paired width-stratified input bootstrap'),
            f,indent=2)
        f.write('\n')
    cases,runs,summary=[],[],[]
    for group,widths in GROUPS.items():
        rows=[r for r in panel if int(r['bits']) in widths]
        if len(rows)!=40: raise ValueError('incomplete group')
        table=grid if group.startswith('grid') else None
        arms={k:(p,table if k in ('joint','stock') else None) for k,p in programs.items()}
        records,launches=tune_study.measure(rows,arms,group)
        if len(records)!=4*8*40: raise ValueError('incomplete comparison')
        cases.extend(records)
        runs.extend(launches)
        vals=tune_study.medians(records)
        for reference in ('stock','tiny','gmp'):
            for chosen in [widths,*[(b,) for b in widths]]:
                strata=[[(v,vals['joint'][key]) for key,v in vals[reference].items() if key[-1]==b] for b in chosen]
                if any(len(s)!=8 for s in strata): raise ValueError('incomplete exact-width sample')
                all_rows=[pair for s in strata for pair in s]
                x,y=map(statistics.mean,zip(*all_rows))
                rng=random.Random(196613+sum(chosen))
                ratios=[]
                for _ in range(4000):
                    draw=[rng.choice(s) for s in strata for _ in s]
                    t,u=map(sum,zip(*draw))
                    ratios.append(t/u)
                ratios.sort()
                width=str(chosen[0]) if len(chosen)==1 else 'pooled'
                summary.append([group,width,reference,len(all_rows),f'{x:.3f}',f'{y:.3f}',f'{x/y:.5f}',
                    f'{ratios[99]:.5f}',f'{ratios[3899]:.5f}',sum(u>v for u,v in all_rows)])
    if pins!={k:bench.sha(p) for k,p in programs.items()} or bench.sha(grid)!=GRID_SHA:
        raise ValueError('binary or table changed')
    with gzip.open(out('cases.tsv.gz'),'xt') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('group round slot arm seed id bits fallback wall_ns cpu_ns'.split())
        w.writerows(cases)
    bench.write_table(out('runs.tsv'),'group round slot arm verified fallbacks process_wall_ns',runs)
    bench.write_table(out('summary.tsv'),
        'group bits reference inputs reference_us joint_us reference_div_joint ci_low ci_high joint_wins',summary)


if __name__=='__main__':
    main()
