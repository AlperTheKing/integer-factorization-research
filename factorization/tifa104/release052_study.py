"""Measure stock releases 0.5.1 and 0.5.2 vs the expanded 0.5.1 package."""
import argparse
import csv
import gzip
import json
from pathlib import Path
from unittest.mock import patch

import bench
import joint_holdout
import tune_study

HERE = Path(__file__).resolve().parent
ENGINES = ('stock051','stock052','expanded051')
COMPARISONS = (('stock052','expanded051'),('stock051','stock052'),('stock051','expanded051'))
GROUPS = joint_holdout.GROUPS


def pins(build, grid, panel):
    if bench.sha(panel) != 'e7fb1f845640482d6a0c904735778459ae47b2aaff884e83cccffaaf6d2e2092':
        raise ValueError('unexpected archived panel')
    if grid.name != 'siqs.tuning' or bench.sha(grid) != joint_holdout.GRID_SHA:
        raise ValueError('unexpected tuning table')
    return {'binaries':{f'{e}-{p}':bench.sha(build/f'{e}-{p}') for e in ENGINES for p in ('default','balanced')},
            'bridges':{p:bench.sha(build/f'driver-{p}.c') for p in ('default','balanced')},
            'panel':bench.sha(panel),'grid':bench.sha(grid),'rounds':'all six three-arm permutations',
            'source_sha256':{p.name:bench.sha(p) for p in (Path(__file__),HERE/'release052_build.py',
                Path(tune_study.__file__),Path(joint_holdout.__file__))}}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('freeze','time','summarize'))
    ap.add_argument('build',type=Path)
    ap.add_argument('grid',type=Path)
    ap.add_argument('prefix',type=Path)
    a=ap.parse_args()
    def out(suffix):
        return Path(str(a.prefix)+'-'+suffix)
    panel=HERE/'joint_holdout-inputs.tsv'
    frozen=pins(a.build,a.grid,panel)
    if a.action=='freeze':
        with out('freeze.json').open('x') as f:
            json.dump(frozen,f,indent=2)
            f.write('\n')
        return
    if frozen!=json.loads(out('freeze.json').read_text()):
        raise ValueError('a frozen input, executable or measurement script changed')
    if a.action=='time':
        with panel.open() as f:
            rows=list(csv.DictReader(f,delimiter='\t'))
        cases=[]
        runs=[]
        for policy in ('default','balanced'):
            for group,widths in GROUPS.items():
                selected=[r for r in rows if int(r['bits']) in widths]
                assert len(selected)==40
                table=a.grid if group.startswith('grid') else None
                arms={e:((a.build/f'{e}-{policy}').resolve(),table) for e in ENGINES}
                records,rounds=tune_study.measure(selected,arms,group)
                cases.extend([[policy,*r] for r in records])
                runs.extend([[policy,*r] for r in rounds])
        assert len(cases)==2880 and len(runs)==72 and all(r[-2]==0 for r in runs)
        assert frozen==pins(a.build,a.grid,panel)
        with gzip.open(out('cases.tsv.gz'),'xt') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow('policy group round slot arm seed id bits fallback wall_ns cpu_ns'.split())
            w.writerows(cases)
        bench.write_table(out('runs.tsv'),'policy group round slot arm verified fallbacks process_ns',runs)
        return
    with gzip.open(out('cases.tsv.gz'),'rt') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    results=[]
    with patch.object(joint_holdout,'COMPARISONS',COMPARISONS):
        for policy in ('default','balanced'):
            cases=[(r['group'],r['round'],r['slot'],r['arm'],r['seed'],r['id'],int(r['bits']),
                    int(r['fallback']),int(r['wall_ns']),int(r['cpu_ns'])) for r in rows if r['policy']==policy]
            results.extend([[policy,*r] for r in joint_holdout.summaries(cases)])
    bench.write_table(out('summary.tsv'),'policy group control candidate n control_us candidate_us ratio ci_low ci_high candidate_wins',results)


if __name__=='__main__':
    main()
