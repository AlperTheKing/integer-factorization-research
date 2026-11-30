"""Compare the fixed finite-base moment score with paired stock and combined controls."""
import argparse
import csv
import gzip
import json
from pathlib import Path

import bench
from fill_runs_study import certify_panel
from joint_holdout import GRID_SHA
from tune_study import measure, medians, paired

HERE = Path(__file__).resolve().parent
PANELS = {'a': (517019, 517043), 'b': (517049, 517067)}
ARMS = ('stock', 'combined', 'candidate')
HINTS = ('default', 'balanced')
FIELDS = 'panel policy round slot arm seed id bits fallback wall_ns cpu_ns'

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'measure', 'summarize'))
    for name in ('build','grid','pari','out'):
        parser.add_argument(name,type=lambda x: Path(x).resolve())
    a = parser.parse_args()
    assert bench.sha(a.grid) == GRID_SHA
    def dest(suffix):
        return a.out / ('base_moment-' + suffix)
    paths = {name:a.build/name for name in (f'{arm}-{hint}' for arm in ARMS for hint in HINTS)}
    identity = {
        'seeds': {k:list(v) for k,v in PANELS.items()}, 'grid': GRID_SHA,
        'arms': {k:bench.sha(p) for k,p in paths.items()},
        'source': {p:bench.sha(HERE/p) for p in ('base_moment.rs','base_moment_build.py','base_moment_study.py')},
        'table':bench.sha(a.build/'moment_table.rs'),
        'score': 'quarter moment of the first size_base-1 odd split or ramified primes, minus log(k)/8; ordinary choice if unsupported',
        'primary': 'general-hint complete-call paired time, candidate vs combined on each of two disjoint 132-input panels; all six orders',
        'diagnostic': 'enumerate every admissible k on both panels, count physically filled sieve positions through full solution under balanced hint; no pooling relations between runs',
    }
    if a.action == 'freeze':
        a.out.mkdir()
        with dest('freeze.json').open('x') as stream:
            json.dump(identity, stream, indent=2)
            stream.write('\n')
        for panel,seeds in PANELS.items():
            path = dest(panel+'-inputs.tsv')
            certify_panel(a,path,seeds,path.name)
        return
    assert json.loads(dest('freeze.json').read_text()) == identity
    if a.action == 'measure':
        data, processes = [], []
        for panel in PANELS:
            cases = bench.read_panel(dest(panel+'-inputs.tsv'))
            arms = ARMS if panel=='a' else ARMS[::-1]
            for hint in (HINTS if panel=='a' else HINTS[::-1]):
                calls, runs = measure(cases,{arm:(paths[f'{arm}-{hint}'],a.grid) for arm in arms},hint)
                data.extend((panel,*r) for r in calls)
                processes.extend((panel,*r) for r in runs)
        assert len(data)==9504 and all(r[-2]==0 for r in processes)
        with gzip.open(dest('cases.tsv.gz'),'xt') as stream:
            writer = csv.writer(stream,delimiter='\t',lineterminator='\n')
            writer.writerow(FIELDS.split())
            writer.writerows(data)
        bench.write_table(dest('runs.tsv'),'panel policy round slot arm verified fallbacks process_ns',processes)
        return
    with gzip.open(dest('cases.tsv.gz'),'rt') as stream:
        data = list(csv.DictReader(stream,delimiter='\t'))
    sums = []
    for panel in PANELS:
        for hint in HINTS:
            rows = [r for r in data if (r['panel'],r['policy'])==(panel,hint)]
            assert len(rows)==2376 and all(r['fallback']=='0' for r in rows)
            values = medians([(hint,r['round'],r['slot'],r['arm'],r['seed'],r['id'],int(r['bits']),
                               0,int(r['wall_ns']),int(r['cpu_ns'])) for r in rows])
            for control,candidate in [('combined','candidate'),('stock','combined'),('stock','candidate')]:
                sums.extend(paired(panel,hint,control,candidate,values))
    bench.write_table(dest('summary.tsv'),'panel policy bits inputs control candidate control_us candidate_us ratio low high wins',sums)

if __name__=='__main__':
    main()
