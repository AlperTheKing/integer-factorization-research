"""Freeze and compare the stock, previous and joint services on two size ranges."""
import argparse
import csv
import gzip
import itertools
import json
from pathlib import Path
import random
import statistics
from unittest.mock import patch

import bench
import ext_study
import tune_study

HERE = Path(__file__).resolve().parent
SEEDS = (152221, 152233)
ENGINES = ('stock', 'merged', 'joint')
GROUPS = {'grid-72-104': (72,80,88,96,104), 'builtin-112-128': (112,116,120,124,128)}
COMPARISONS = (('merged','joint'), ('stock','joint'), ('stock','merged'))
GRID_SHA = '1343631adb817a7999b7786723111bb188d3c6eeb0cbc17d6300ccb7ef852013'
ARCHIVED_PANEL = HERE/'joint_holdout-inputs.tsv'


def freeze_info(exes, grid):
    if grid.name != 'siqs.tuning' or bench.sha(grid) != GRID_SHA:
        raise ValueError('expected the frozen official grid in a native tuning directory')
    return dict(seeds=SEEDS, widths=GROUPS, pairs_per_seed_per_width=ext_study.PER_SEED,
        engine_sha256={name:bench.sha(path) for name,path in exes.items()},
        grid_sha256=GRID_SHA, group_policy='BALANCED one thread; narrow shared grid; wider built-in',
        primary='merged / joint separately for the 40 inputs in each range',
        secondary=['stock / joint','stock / merged'], order=list(itertools.permutations(ENGINES)),
        endpoint='ratio of means of per-input wall-time medians; six observations per input per arm',
        intervals='width-stratified paired bootstrap; 4000 resamples, sorted indices 99 and 3899',
        source_sha256={p.name:bench.sha(p) for p in
            (Path(__file__),Path(bench.__file__),Path(ext_study.__file__),Path(tune_study.__file__))})


def sample(pari):
    rows = []
    for widths in GROUPS.values():
        with patch.object(ext_study,'SEEDS',SEEDS), patch.object(ext_study,'WIDTHS',widths):
            rows.extend(ext_study.generate(pari))
    if len({row['n_hex'] for row in rows}) != 80:
        raise ValueError('expected 80 unique products')
    return rows


def check_manifests(rows, target):
    products = {int(r['n_hex'],16) for r in rows}
    for path in HERE.parent.glob('**/*inputs*.tsv'):
        if path.resolve() in {target.resolve(),ARCHIVED_PANEL.resolve()}:
            if path.read_text() != ext_study.payload(rows):
                raise ValueError(f'archived manifest differs from the seed-generated panel: {path}')
            continue
        with path.open() as f:
            reader = csv.DictReader((s for s in f if not s.startswith('#')),delimiter='\t')
            if reader.fieldnames and 'n_hex' in reader.fieldnames:
                if any(int(r['n_hex'],16) in products for r in reader):
                    raise ValueError(f'product overlaps {path}')


def summaries(case_rows):
    for group,widths in GROUPS.items():
        vals = tune_study.medians([row for row in case_rows if row[0] == group])
        for ref,candidate in COMPARISONS:
            keys = sorted(vals[ref])
            if set(keys) != set(vals[candidate]) or len(keys) != 40:
                raise ValueError('incomplete group')
            strata = [[(vals[ref][k],vals[candidate][k]) for k in keys if k[-1] == bits]
                      for bits in widths]
            if any(len(s) != 8 for s in strata):
                raise ValueError('incomplete width stratum')
            x,y = map(statistics.mean,zip(*itertools.chain.from_iterable(strata)))
            rng = random.Random(196613+sum(widths))
            ratios = []
            for _ in range(4000):
                a,b = map(sum, zip(*(rng.choice(s) for s in strata for _ in s)))
                ratios.append(a/b)
            ratios.sort()
            wins = sum(a>b for s in strata for a,b in s)
            yield [group,ref,candidate,40,f'{x:.3f}',f'{y:.3f}',f'{x/y:.5f}',
                   f'{ratios[99]:.5f}',f'{ratios[3899]:.5f}',wins]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['freeze','generate','time','check'])
    for name in (*ENGINES, 'grid','pari','prefix'):
        parser.add_argument(name,type=Path)
    a = parser.parse_args()
    def out(suffix):
        return Path(str(a.prefix)+'-'+suffix)
    exes = {name:getattr(a,name).resolve() for name in ENGINES}
    grid = a.grid.resolve()
    pins = json.dumps(freeze_info(exes,grid),indent=2)+'\n'
    if a.action == 'freeze':
        with out('freeze.json').open('x') as f:
            f.write(pins)
        return
    if out('freeze.json').read_text() != pins:
        raise ValueError('frozen settings, binaries or harness changed')
    rows = sample(a.pari)
    manifest = out('inputs.tsv')
    check_manifests(rows, manifest)
    if a.action == 'generate':
        with manifest.open('x') as f:
            f.write(ext_study.payload(rows))
        return
    if manifest.read_text() != ext_study.payload(rows):
        raise ValueError('saved panel differs from the regenerated labels')
    if a.action == 'check':
        print('80 regenerated products and 160 prime labels passed')
        return
    cases,runs = [],[]
    for group,widths in GROUPS.items():
        selected = [r for r in rows if int(r['bits']) in widths]
        table = grid if group.startswith('grid') else None
        arms = {name:(exe,table) for name,exe in exes.items()}
        records,controls = tune_study.measure(selected,arms,group)
        cases.extend(records)
        runs.extend(controls)
    if len(cases)!=1440 or len(runs)!=36 or json.dumps(freeze_info(exes,grid),indent=2)+'\n'!=pins:
        raise ValueError('incomplete measurement or changed executable/table')
    with gzip.open(out('cases.tsv.gz'),'xt') as f:
        w = csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('group round slot arm seed id bits fallback wall_ns cpu_ns'.split())
        w.writerows(cases)
    bench.write_table(out('runs.tsv'),'group round slot arm verified fallbacks process_ns',runs)
    bench.write_table(out('summary.tsv'),
        'group control candidate n control_us candidate_us ratio ci_low ci_high candidate_wins',
        summaries(cases))


if __name__=='__main__':
    main()
