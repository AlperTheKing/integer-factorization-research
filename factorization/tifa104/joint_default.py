"""Recheck the expanded archive using the ordinary one-integer interface and the frozen grid."""
import argparse
import gzip
import json
from pathlib import Path
import csv
import bench
from build_variant import link
from tune_study import measure, medians, paired

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('stock_build','merged_default','package','table','gmp','flint','mpfr','out'):
        p.add_argument(name,type=Path)
    a = p.parse_args()
    a.out.mkdir()
    if a.table.name!='siqs.tuning' or bench.sha(a.table)!=bench.sha(HERE/'tune-grid.tuning'):
        raise ValueError('supply the frozen official grid named siqs.tuning')
    binary = a.out/'service'
    link(a.stock_build,binary,HERE.parent/'hasse104/tifa_driver.c',[],a.flint,a.gmp,a.mpfr,
         archive=a.package/'libtifa-fast.a')
    arms = {'stock':(a.stock_build/'tifa-service',a.table),'merged':(a.merged_default,a.table),
            'joint':(binary,a.table)}
    panel = HERE/'reflect-holdout-inputs.tsv'
    pins = dict(panel=bench.sha(panel), grid=bench.sha(a.table), arms={k:bench.sha(exe) for k,(exe,t) in arms.items()})
    (a.out/'pins.json').write_text(json.dumps(pins,indent=2)+'\n')
    cases,runs = measure(bench.read_panel(panel),arms,'default')
    means = medians(cases)
    results = [row for ref in ('stock','merged') for row in paired('repeat','default',ref,'joint',means)]
    bench.write_table(a.out/'summary.tsv','stage policy bits inputs reference candidate reference_us joint_us ratio ci_low ci_high input_wins',results)
    bench.write_table(a.out/'runs.tsv','policy rep slot arm verified fallbacks elapsed_ns',runs)
    with gzip.open(a.out/'cases.tsv.gz','wt') as f:
        w = csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('policy rep slot engine seed id bits fallback wall_ns cpu_ns'.split())
        w.writerows(cases)
    if any(fb for _,_,_,_,_,fb,_ in runs):
        raise ValueError('fallback used')


if __name__=='__main__':
    main()
