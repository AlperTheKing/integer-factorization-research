"""Measure the native released scorer followed by each admissible multiplier on identical inputs."""
import argparse
import csv
import gzip
import io
import json
import os
from collections import defaultdict
from pathlib import Path
import random
import statistics
import subprocess

import bench
from base_moment_study import PANELS
from build_variant import compile_objects, link, source_root
from tail_build import one

HERE = Path(__file__).resolve().parent
ROUNDS = 8

def build(a):
    a.build.mkdir()
    source = (source_root(a.stock)/'lib/utils/src/funcs.c').read_text()
    anchor = '    if ((mult != 1) && mpz_divisible_ui_p(n, mult)) {'
    body = one(source,anchor,'''    extern unsigned moment_slot, moment_actual;
    if (moment_slot < ncand) {
        imult = cand[moment_slot];
        mult = ks_mults[imult];
    }
    moment_actual = mult;
''' + anchor)
    objects = compile_objects(a.stock,a.build/'obj',{'funcs.c':body})
    driver = a.driver.read_text()
    driver = one(driver,'int main(void)','unsigned moment_slot, moment_actual;\nint main(void)')
    driver = one(driver,'    while (fgets(line, sizeof(line), stdin)) {','''    while (fgets(line, sizeof(line), stdin)) {
        char *extra = strrchr(line, '\\t');
        if (!extra) abort();
        moment_slot = (unsigned)strtoul(extra + 1, NULL, 10);
        moment_actual = 0;''')
    driver = '#include <string.h>\n'+driver
    driver = one(driver,r'fallback\twall_ns\tcpu_ns"',r'fallback\twall_ns\tcpu_ns\tk"')
    driver = one(driver,r'PRIu64 "\n",',r'PRIu64 "\t%u\n",')
    driver = one(driver,'fallback, wall, cpu);','fallback, wall, cpu, moment_actual);')
    bridge = a.build/'driver.c'
    bridge.write_text(driver)
    link(a.stock,a.build/'service',bridge,objects,a.flint,a.gmp,a.mpfr,archive=a.combined/'libtifa-root-product.a')

def read(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter='\t'))

def measure(a):
    service = a.build/'service'
    labels = {r['n_hex']:r for name in PANELS for r in read(a.results/f'base_moment-{name}-inputs.tsv')}
    entries = read(a.results/'base_moment-work.tsv')
    settings = {'rounds':ROUNDS,'shuffle_seed':605013,
                'service':bench.sha(service),'study':bench.sha(Path(__file__)), 'grid':bench.sha(a.grid),
                'cells':len(entries),'order':'four independently shuffled orders, each followed by its reversal',
                'scope':'single-thread balanced hint, native KS scoring paid for all cells, per-input actual k verified'}
    with (a.results/'base_moment-time-freeze.json').open('x') as f:
        json.dump(settings,f,indent=2)
        f.write('\n')
    with gzip.open(a.results/'base_moment-time.tsv.gz','xt') as stream:
        writer=csv.writer(stream,delimiter='\t',lineterminator='\n')
        writer.writerow('round n_hex k wall_ns cpu_ns'.split())
        for rep in range(ROUNDS):
            order=entries.copy()
            random.Random(605013 + rep//2).shuffle(order)
            if rep%2:
                order.reverse()
            payload=['\t'.join(bench.FIELDS+['slot'])]
            for r in order:
                n=r['n_hex']
                payload.append('\t'.join([*(labels[n][k] for k in bench.FIELDS),r['slot']]))
            proc=subprocess.run([service],input='\n'.join(payload)+'\n',text=True,capture_output=True,check=True,
                                env=dict(os.environ,TIFA_TUNING_DIR=str(a.grid.parent),OMP_NUM_THREADS='1'),timeout=150)
            assert not proc.stderr
            for r,v in zip(order,csv.DictReader(io.StringIO(proc.stdout),delimiter='\t'),strict=True):
                n=r['n_hex']
                assert all(v[k]==labels[n][k] for k in bench.FIELDS) and v['fallback']=='0' and v['k']==r['k']
                writer.writerow((rep,n,r['k'],v['wall_ns'],v['cpu_ns']))

def summary(a):
    grouped=defaultdict(lambda:defaultdict(list))
    with gzip.open(a.results/'base_moment-time.tsv.gz','rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            times=grouped[r['n_hex']][int(r['k'])]
            assert len(times)==int(r['round'])
            times.append(int(r['wall_ns']))
    sums=defaultdict(list)
    for row in read(a.results/'base_moment-choice.tsv'):
        times=grouped[row['n_hex']]
        assert all(len(v)==ROUNDS for v in times.values())
        med={k:statistics.median(v) for k,v in times.items()}
        # Independent blocks; each half contains two shuffled orders and their reversals.
        halves=[{k:statistics.median(v[start:start+4]) for k,v in times.items()} for start in (0,4)]
        regular=int(row['native_k'])
        scores=[med[int(row[k])] for k in ('native_k','moment_k','all_residue_moment_k','oracle_k')]
        held=sum(halves[1-j][min(halves[j],key=halves[j].get)] for j in (0,1))/2
        ref=sum(h[regular] for h in halves)/2
        scores.extend([min(med.values()),ref,held])
        sums[row['panel']].append(scores)
    out=[]
    for panel,t in sums.items():
        m=[statistics.mean(col)/1000 for col in zip(*t,strict=True)]
        out.append((panel,len(t),*(f'{x:.3f}' for x in m),f'{m[0]/m[4]:.5f}',f'{m[5]/m[6]:.5f}'))
    bench.write_table(a.results/'base_moment-time-summary.tsv','panel n native_us moment_us all_residue_moment_us fewest_positions_us observed_min_us half_native_us held_choice_us observed_ratio held_ratio',out)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='action',required=True)
    for name,params in [('build',('stock','combined','driver','flint','gmp','mpfr','build')),('measure',('build','grid','results')),('summary',('results',))]:
        parser=sub.add_parser(name)
        for param in params:
            parser.add_argument(param,type=lambda s:Path(s).resolve())
    args=ap.parse_args()
    {'build':build,'measure':measure,'summary':summary}[args.action](args)
