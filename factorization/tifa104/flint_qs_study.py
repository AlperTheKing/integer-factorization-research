"""Direct FLINT SIQS and the expanded TIFA package on the published balanced 80-case panel."""
import argparse
import contextlib
import csv
import gzip
import io
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import tempfile
import time
import bench
from ext_study import payload
from joint_holdout import ARCHIVED_PANEL, GRID_SHA, GROUPS
from tune_study import medians

HERE = Path(__file__).resolve().parent
ARMS = ('joint','flint_qs')
WILLIAMS = [(0,1,3,2), (1,2,0,3), (2,3,1,0), (3,0,2,1)]


def batch(executable, rows, count, env):
    # The parent prepares the same round-robin shards for either executable.
    with contextlib.ExitStack() as files:
        prepared = []
        for i in range(count):
            shard = rows[i::count]
            src = files.enter_context(tempfile.TemporaryFile())
            dest = files.enter_context(tempfile.TemporaryFile())
            src.write(payload(shard).encode())
            src.seek(0)
            prepared.append((shard,src,dest))
        children = []
        start = time.monotonic_ns()
        for _,src,dest in prepared:
            children.append(subprocess.Popen([executable], stdin=src,stdout=dest,env=env))
        rss = []
        for child in children:
            _,status,usage = os.wait4(child.pid,0)
            child.returncode = os.waitstatus_to_exitcode(status)
            if child.returncode:
                raise RuntimeError(f'{executable} exited {child.returncode}')
            rss.append(usage.ru_maxrss * (1 if sys.platform=='darwin' else 1024))
        elapsed = time.monotonic_ns()-start
        observations = []
        for shard,_,dest in prepared:
            dest.seek(0)
            output = list(csv.DictReader(io.StringIO(dest.read().decode()),delimiter='\t'))
            for result,expected in zip(output,shard,strict=True):
                if any(result[k]!=expected[k] for k in bench.FIELDS):
                    raise ValueError('factor labels or input mismatch')
                if result['fallback'] not in ('0','1','2') or min(int(result[k]) for k in ('wall_ns','cpu_ns'))<=0:
                    raise ValueError('invalid observation')
            observations.extend(output)
        return observations,elapsed,max(rss)


def summaries(group,widths,cases):
    v = medians(cases)
    for use in [widths, *[(w,) for w in widths]]:
        strata = [[(v['flint_qs'][k], v['joint'][k]) for k in sorted(v['joint']) if k[-1]==w] for w in use]
        if any(len(s)!=8 for s in strata):
            raise ValueError('incomplete width')
        pairs = [pair for s in strata for pair in s]
        a,b = map(statistics.mean, zip(*pairs))
        rng = random.Random(196613+sum(use))
        ratios = []
        for _ in range(4000):
            x,y = map(sum,zip(*(rng.choice(s) for s in strata for _ in s)))
            ratios.append(x/y)
        ratios.sort()
        yield [group, use[0] if len(use)==1 else 'pooled',len(pairs),f'{a:.3f}',f'{b:.3f}',
               f'{a/b:.5f}',f'{ratios[99]:.5f}',f'{ratios[3899]:.5f}',sum(x>y for x,y in pairs)]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in (*ARMS,'grid','prefix'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    exe={arm:getattr(a,arm).resolve() for arm in ARMS}
    grid=a.grid.resolve()
    original=json.loads((HERE/'joint_holdout-freeze.json').read_text())
    if bench.sha(grid)!=GRID_SHA or grid.name!='siqs.tuning' or bench.sha(exe['joint'])!=original['engine_sha256']['joint']:
        raise ValueError('joint executable or registered grid changed')
    def out(suffix):
        return Path(str(a.prefix)+'-'+suffix)
    def pins():
        sources=[Path(__file__),HERE/'flint_qs_adapter.c',HERE/'flint_qs_build.py',HERE/'flint_qs_test.c']
        return dict(programs={k:bench.sha(s) for k,s in exe.items()},sources={s.name:bench.sha(s) for s in sources},
                    panel=bench.sha(ARCHIVED_PANEL), grid=bench.sha(grid),
                    workers='single input in each process, 1 / 6 independent round-robin workers for throughput',
                    scalar='eight paired AB BA BA AB AB BA BA AB passes per group, input order reversed and rotated',
                    batch='four cold-launch Williams orders per group with 40 inputs each',
                    outcome='input medians, then width-stratified ratio of means, 4000 paired resamples')
    frozen=pins()
    with out('freeze.json').open('x') as f:
        f.write(json.dumps(frozen,indent=2)+'\n')
    with ARCHIVED_PANEL.open() as f:
        panel=list(csv.DictReader(f,delimiter='\t'))
    cases,runs,summary=[],[],[]
    with tempfile.TemporaryDirectory() as empty:
        for group,widths in GROUPS.items():
            group_rows=[r for r in panel if int(r['bits']) in widths]
            def sample(phase,rep,slot,arm,workers,rows):
                env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(grid.parent) if arm=='joint' and group.startswith('grid') else empty)
                results,wall,rss=batch(exe[arm],rows,workers,env)
                fb=[int(r['fallback']) for r in results]
                partial,full=recoveries(arm,fb)
                runs.append([phase,group,rep,slot,arm,workers,len(results),partial,full,wall,rss])
                return [(group,rep,slot,arm,r['seed'],r['id'],int(r['bits']),int(r['fallback']),int(r['wall_ns']),int(r['cpu_ns'])) for r in results]
            local=[]
            for rep in range(8):
                rows=group_rows[::-1] if rep%2 else group_rows[:]
                pos=7*rep%len(rows)
                for slot,arm in enumerate(ARMS if rep%4 in (0,3) else ARMS[::-1]):
                    local.extend(sample('single',rep,slot,arm,1,rows[pos:]+rows[:pos]))
            if len(local)!=640: raise ValueError('incomplete timing records')
            cases.extend(local)
            summary.extend(summaries(group,widths,local))
        cells=[(arm,w) for w in (1,6) for arm in ARMS]
        for group,widths in GROUPS.items():
            rows=[r for r in panel if int(r['bits']) in widths]
            for rep,order in enumerate(WILLIAMS):
                pos=(7*rep)%len(rows)
                for slot,idx in enumerate(order):
                    arm,workers=cells[idx]
                    sample('throughput',rep,slot,arm,workers,rows[pos:]+rows[:pos])
    if pins()!=frozen or len(runs)!=64:
        raise ValueError('modified protocol or incomplete runs')
    with gzip.open(out('cases.tsv.gz'),'xt') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('group round slot arm seed id bits fallback wall_ns cpu_ns'.split())
        w.writerows(cases)
    bench.write_table(out('runs.tsv'),'phase group round slot arm workers verified partial_recoveries complete_fallbacks process_wall_ns largest_child_peak_rss_bytes',runs)
    bench.write_table(out('summary.tsv'),'group bits n flint_us joint_us flint_div_joint ci_low ci_high joint_wins',summary)


def recoveries(arm,status):
    if arm=='joint':
        if any(code not in (0,1) for code in status):
            raise ValueError('invalid TIFA completion code')
        return 0,status.count(1)
    if arm!='flint_qs' or any(code not in (0,1,2) for code in status):
        raise ValueError('invalid FLINT QS completion code')
    return status.count(1),status.count(2)


if __name__=='__main__':
    main()
