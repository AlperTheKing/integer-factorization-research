"""Confirm the selected balanced-only X strategy on an independently seeded third panel."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import bench
from fill_runs_study import batch_measure,certify_panel
from joint_holdout import GRID_SHA
from tune_study import measure,medians,paired

HERE=Path(__file__).resolve().parent
SEEDS=(484501,484523)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['freeze','measure','parallel'])
    for k in ('build','stock_services','grid','pari','prefix'):
        p.add_argument(k,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    def out(s):return Path(f'{a.prefix}-c-{s}')
    programs={'stock':a.stock_services/'stock052-balanced','base':a.build/'base-balanced','x':a.build/'x-balanced'}
    frozen=dict(seeds=list(SEEDS),policy='balanced',primary='base/x on third panel; lower 95% >1 confirms',
                secondary='stock/x directly; one and six independent-worker batches only after primary confirmation',
                locked='no changes to timed archives or policy after the two-panel factorial',
                scalar_rounds='all six arm order permutations',binaries={k:bench.sha(v) for k,v in programs.items()},
                sources={p.name:bench.sha(p) for p in [Path(__file__),HERE/'packed_numerator_study.py',
                    HERE/'tune_study.py',HERE/'fill_runs_study.py',HERE/'packed_numerator_build.py']},
                grid=bench.sha(a.grid),pari=bench.sha(a.pari))
    assert a.grid.name=='siqs.tuning' and frozen['grid']==GRID_SHA
    if a.action=='freeze':
        with out('freeze.json').open('x') as f:json.dump(frozen,f,indent=2);f.write('\n')
        certify_panel(a,out('inputs.tsv'),SEEDS,'packed_numerator-c-inputs.tsv')
        return
    assert json.loads(out('freeze.json').read_text())==frozen
    panel=bench.read_panel(out('inputs.tsv'))
    if a.action=='measure':
        records,runs=measure(panel,{k:(v,a.grid) for k,v in programs.items()},'balanced')
        assert len(records)==2376 and all(r[7]==0 for r in records)
        with gzip.open(out('cases.tsv.gz'),'xt') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow('hint round slot arm seed id bits fallback wall_ns cpu_ns'.split());w.writerows(records)
        bench.write_table(out('runs.tsv'),'hint round slot arm verified fallback process_wall_ns',runs)
        vals=medians(records)
        summary=[]
        for control,candidate in [('base','x'),('stock','x'),('stock','base')]:
            summary.extend(paired('c','balanced',control,candidate,vals))
        bench.write_table(out('summary.tsv'),'panel hint bits n reference arm reference_us arm_us ratio lo95 hi95 wins',summary)
    else:
        with out('summary.tsv').open() as f:
            r=next(csv.DictReader(f,delimiter='\t'))
        assert r['reference']=='base' and r['arm']=='x' and float(r['lo95'])>1
        env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(a.grid.parent))
        records=batch_measure(panel,programs,env)
        bench.write_table(out('batches.tsv'),'round slot arm workers verified elapsed_ns',records)


if __name__=='__main__':
    main()
