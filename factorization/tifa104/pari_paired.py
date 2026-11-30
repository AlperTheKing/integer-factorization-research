"""Paired eight-pass N-only comparison, peak-RSS controls and an untimed PARI route census."""
import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile

import bench
from ext_study import payload
from joint_holdout import ARCHIVED_PANEL, GRID_SHA, GROUPS
from memory import run as peak_rss
from tune_study import measure, medians

HERE = Path(__file__).resolve().parent


def summarize(group, widths, cases):
    v = medians(cases)
    for use in [widths, *[(w,) for w in widths]]:
        strata = [[(v['pari'][k], v['joint'][k]) for k in sorted(v['pari']) if k[-1] == w] for w in use]
        if any(len(s) != 8 for s in strata):
            raise ValueError('expected eight distinct inputs per width')
        rows = [r for s in strata for r in s]
        p,j = map(statistics.mean, zip(*rows))
        rng = random.Random(196613 + sum(use))
        ratios = []
        for _ in range(4000):
            a,b = map(sum, zip(*(rng.choice(s) for s in strata for _ in s)))
            ratios.append(a/b)
        ratios.sort()
        yield (group, use[0] if len(use)==1 else 'pooled', len(rows), f'{p:.3f}', f'{j:.3f}',
               f'{p/j:.5f}', f'{ratios[99]:.5f}', f'{ratios[3899]:.5f}', sum(x>y for x,y in rows))


def routes(trace, rows):
    result = subprocess.run([trace], input=payload(rows), capture_output=True, text=True, check=True)
    for got, expected in zip(csv.DictReader(io.StringIO(result.stdout), delimiter='\t'), rows, strict=True):
        if any(got[k]!=expected[k] for k in bench.FIELDS) or got['fallback']!='0':
            raise ValueError('trace did not return the certified factorization')
    stages = {}
    for line in result.stderr.splitlines():
        if line.startswith('INPUT '):
            n = line.split()[1]
            stages[n] = []
        elif line.startswith('IFAC: trying ') or line.startswith('IFAC: forcing '):
            stages[n].append(line.split()[2])
    for r in rows:
        hits = stages[r['n_hex']]
        yield [r['bits'], r['n_hex'], ','.join(hits), hits[-1] if hits else 'preliminary']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('build', 'grid', 'prefix'):
        parser.add_argument(arg, type=Path)
    a = parser.parse_args()
    grid = a.grid.resolve()
    if grid.name != 'siqs.tuning' or bench.sha(grid) != GRID_SHA:
        raise ValueError('expected the registered narrow-width grid')
    sources = [Path(__file__), HERE/'pari_build.py', HERE/'tune_study.py', HERE/'memory.py']
    programs = {k:(a.build/k).resolve() for k in ('joint', 'pari')}
    trace = (a.build/'pari-trace').resolve()
    def out(suffix):
        return Path(str(a.prefix)+'-'+suffix)
    def pins():
        return dict(programs={k:bench.sha(p) for k,p in programs.items()}, trace=bench.sha(trace),
                    sources={p.name:bench.sha(p) for p in sources}, panel=bench.sha(ARCHIVED_PANEL),
                    grid=bench.sha(grid), groups=GROUPS, orders='AB BA BA AB repeated with shifted input order',
                    reference='PARI 2.19.1 factorint(N,0), single engine, native default stages',
                    joint='expanded TIFA 0.5.1, one thread, RANDOM hint everywhere, narrow fixed grid')
    frozen = pins()
    with out('freeze.json').open('x') as f:
        f.write(json.dumps(frozen,indent=2)+'\n')
    with ARCHIVED_PANEL.open() as f:
        panel = list(csv.DictReader(f,delimiter='\t'))
    cases, runs, summaries, memory, census = [], [], [], [], []
    for group,widths in GROUPS.items():
        rows = [r for r in panel if int(r['bits']) in widths]
        table = grid if group.startswith('grid') else None
        arms = {'joint':(programs['joint'],table), 'pari':(programs['pari'],None)}
        local = []
        for series in (0,1):
            shift = 11*series
            batch, launches = measure(rows[shift:]+rows[:shift], arms, group)
            local.extend((g, i+4*series, *rest) for g,i,*rest in batch)
            runs.extend((g, i+4*series, *rest) for g,i,*rest in launches)
        if len(local)!=640 or any(r[7]!=0 for r in local):
            raise ValueError('incomplete observations or external fallback')
        cases.extend(local)
        summaries.extend(summarize(group, widths, local))
    # Outside all timed comparisons. Every wait4 sample uses a new, verified child.
    with tempfile.TemporaryDirectory() as empty:
        for group,widths in GROUPS.items():
            rows = [r for r in panel if int(r['bits']) in widths]
            for rep in range(4):
                sequence = rows[rep*7:]+rows[:rep*7]
                data = payload(sequence).encode('ascii')
                for slot,arm in enumerate(tuple(programs)[::1 if rep%2==0 else -1]):
                    os.environ['TIFA_TUNING_DIR'] = str(grid.parent) if arm=='joint' and group.startswith('grid') else empty
                    rss = peak_rss(programs[arm], data, sequence)
                    memory.append((group, rep, slot, arm, len(sequence), rss))
            census.extend(routes(trace,rows))
    if pins()!=frozen or len(runs)!=32 or len(memory)!=16 or len(census)!=80:
        raise ValueError('incomplete study or modified controls')
    with gzip.open(out('cases.tsv.gz'),'xt') as f:
        w = csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('group pass slot arm seed id bits fallback wall_ns cpu_ns'.split())
        w.writerows(cases)
    bench.write_table(out('runs.tsv'), 'group pass slot arm verified fallbacks wall_ns', runs)
    bench.write_table(out('summary.tsv'), 'group bits n pari_us joint_us pari_div_joint ci_low ci_high joint_wins', summaries)
    bench.write_table(out('rss.tsv'), 'group round slot arm verified peak_rss_bytes', memory)
    bench.write_table(out('routes.tsv'), 'bits n_hex stages last_entered', census)


if __name__=='__main__':
    main()
