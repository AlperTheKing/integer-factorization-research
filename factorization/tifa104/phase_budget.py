"""Compare the phase diagnostic and packaged service, and account for complete wall time."""
import argparse
import collections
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

HERE = Path(__file__).resolve().parent
PHASES = ('siqs_other','init','clear','collect_other','fill','scan','values_filter',
          'smooth','matrix','linear','extract','outside_siqs')
COLLECT = ('collect_other','fill','scan','values_filter','smooth')
ROUNDS = 6


def measurements(program,panel,env,work,diagnostic):
    result = subprocess.run([program],input=payload(panel),capture_output=True,text=True,
                            check=True,cwd=work,env=env,timeout=90)
    out = list(csv.DictReader(io.StringIO(result.stdout),delimiter='\t'))
    data = []
    phase_rows = result.stderr.splitlines()
    if len(phase_rows) != (len(panel) if diagnostic else 0):
        raise ValueError('missing instrumentation or unexpected stderr')
    for index,(r,target) in enumerate(zip(out,panel,strict=True)):
        elapsed = int(r['wall_ns'])
        if (r['fallback']!='0' or elapsed<=0 or int(r['cpu_ns'])<=0 or
            any(target[k] != r[k] for k in bench.FIELDS)):
            raise ValueError('factorization/labels/clock check failed')
        if diagnostic:
            tag,number,count,*raw = phase_rows[index].split()
            values = [int(x) for x in raw]
            if tag!='PHASE' or number!=r['n_hex'] or len(values)!=len(PHASES)-1:
                raise ValueError('incorrect tagged phase record')
            values.append(elapsed-sum(values))
            if min(values)<0:
                raise ValueError('phase sum exceeds complete call time')
        else:
            count,values = '', ['']*len(PHASES)
        data.append(dict(n_hex=r['n_hex'],bits=int(r['bits']),wall_ns=elapsed,
                         cpu_ns=int(r['cpu_ns']),switches=count,**dict(zip(PHASES,values))))
    return data


def summarize(group,records):
    byinput = collections.defaultdict(lambda: collections.defaultdict(list))
    for row in records:
        byinput[row['bits'],row['n_hex']][row['arm']].append(row)
    cases, per_input = [],[]
    for (bits,n),arms in sorted(byinput.items()):
        if len(arms['production'])!=ROUNDS or len(arms['diagnostic'])!=ROUNDS:
            raise ValueError('incomplete paired observations')
        prod = statistics.median(r['wall_ns'] for r in arms['production'])
        diag = sorted(arms['diagnostic'],key=lambda r:r['wall_ns'])
        central = diag[ROUNDS//2-1:ROUNDS//2+1]
        phases = {k:statistics.mean(r[k] for r in central) for k in PHASES}
        total = statistics.mean(r['wall_ns'] for r in central)
        if sum(phases.values())!=total:
            raise ValueError('median phase vectors do not conserve total time')
        cases.append((bits,prod,total,phases))
        per_input.append([group,bits,n,f'{prod:.1f}',f'{total:.1f}',f'{total/prod:.6f}',
                          *[f'{phases[k]:.1f}' for k in PHASES]])
    prod = statistics.mean(x[1] for x in cases)
    diag = statistics.mean(x[2] for x in cases)
    portions = {k:statistics.mean(x[3][k] for x in cases) for k in PHASES}
    geometry = []
    for name,subset in [('fill_only',('fill',)),('fill_and_scan',('fill','scan')),('collection',COLLECT)]:
        amt = sum(portions[k] for k in subset)
        geometry.append([group,name,len(cases),f'{amt/1000:.3f}',f'{amt/diag:.6f}',f'{diag/(diag-amt):.5f}'])
    rng = random.Random(295373+min(GROUPS[group]))
    strata = [[r for r in cases if r[0]==b] for b in GROUPS[group]]
    ratios = []
    for _ in range(4000):
        draws = [rng.choice(s) for s in strata for _ in s]
        ratios.append(sum(r[2] for r in draws)/sum(r[1] for r in draws))
    ratios.sort()
    summary = [group,len(cases),f'{prod/1000:.3f}',f'{diag/1000:.3f}',f'{diag/prod:.5f}',
               f'{ratios[99]:.5f}',f'{ratios[3899]:.5f}']
    stages = [[group,k,f'{v/1000:.3f}',f'{v/diag:.6f}'] for k,v in portions.items()]
    return summary,stages,geometry,per_input


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('production','diagnostic','grid','prefix'):
        p.add_argument(k,type=Path)
    a = p.parse_args()
    programs = {k:getattr(a,k).resolve() for k in ('production','diagnostic')}
    out = lambda suffix: Path(str(a.prefix)+'-'+suffix)
    frozen = json.loads((HERE/'joint_holdout-freeze.json').read_text())
    if (bench.sha(programs['production'])!=frozen['engine_sha256']['joint']
        or a.grid.name!='siqs.tuning' or bench.sha(a.grid)!=GRID_SHA):
        raise ValueError('expected the actual joint package and the official tuning table')
    hashes = {k:bench.sha(v) for k,v in (programs|{'grid':a.grid,'panel':ARCHIVED_PANEL}).items()}
    with out('freeze.json').open('x') as f:
        json.dump(dict(hashes=hashes,rounds=ROUNDS,harness=bench.sha(Path(__file__)),
                       input='previous joint holdout used as diagnostic panel'),f,indent=2)
        f.write('\n')
    with ARCHIVED_PANEL.open() as f:
        panel = list(csv.DictReader(f,delimiter='\t'))
    all_cases,summary,stages,ceilings,per_input = [],[],[],[],[]
    with tempfile.TemporaryDirectory() as work:
        for group,widths in GROUPS.items():
            rows = [r for r in panel if int(r['bits']) in widths]
            if len(rows)!=40:
                raise ValueError('expected 40 inputs in each range')
            env = dict(os.environ,OMP_NUM_THREADS='1',
                       TIFA_TUNING_DIR=str(a.grid.resolve().parent) if group.startswith('grid') else work)
            records = []
            for rep in range(ROUNDS):
                seq = rows[::-1] if rep%2 else rows[:]
                shift = 47*rep%len(seq)
                seq = seq[shift:]+seq[:shift]
                for slot,arm in enumerate(reversed(programs) if rep%2 else programs):
                    results = measurements(programs[arm],seq,env,work,arm=='diagnostic')
                    records.extend(dict(group=group,round=rep,slot=slot,arm=arm,**r) for r in results)
            stat,parts,limits,inputs = summarize(group,records)
            all_cases.extend(records)
            summary.append(stat)
            stages.extend(parts)
            ceilings.extend(limits)
            per_input.extend(inputs)
    if hashes != {k:bench.sha(v) for k,v in (programs|{'grid':a.grid,'panel':ARCHIVED_PANEL}).items()}:
        raise ValueError('an input, executable or parameter table changed')
    with gzip.open(out('cases.tsv.gz'),'xt') as f:
        w=csv.DictWriter(f,fieldnames=all_cases[0].keys(),delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(all_cases)
    bench.write_table(out('summary.tsv'),'group inputs production_us diagnostic_us diagnostic_div_production ci_low ci_high',summary)
    bench.write_table(out('stages.tsv'),'group exclusive_phase mean_us diagnostic_fraction',stages)
    bench.write_table(out('ceilings.tsv'),'group removed_component inputs mean_us diagnostic_fraction amdahl_limit',ceilings)
    bench.write_table(out('per-input.tsv'),'group bits n_hex production_ns diagnostic_ns diagnostic_div_production '+' '.join(PHASES),per_input)


if __name__=='__main__':
    main()
