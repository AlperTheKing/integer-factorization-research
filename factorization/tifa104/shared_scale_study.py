"""Two prospective paired panels for changing the common extraction scale."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import bench
from fill_runs_study import certify_panel
from joint_holdout import GRID_SHA
from tune_study import measure, medians, paired

HERE=Path(__file__).resolve().parent
PANELS={'a':(482221,482249),'b':(482263,482281)}
NAMES=('stock','combined','candidate')
POLICIES=('default','balanced')
HEADER='panel policy round slot arm seed id bits fallback wall_ns cpu_ns'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('freeze','measure','summary'))
    for key in ('build','grid','pari','prefix'):
        ap.add_argument(key,type=Path)
    a=ap.parse_args()
    assert a.grid.name=='siqs.tuning' and bench.sha(a.grid)==GRID_SHA
    def out(suffix):
        return Path(str(a.prefix)+'-'+suffix)
    exes={(hint,n):(a.build/f'{n}-{hint}').resolve() for hint in POLICIES for n in NAMES}
    frozen={'seeds':{k:list(v) for k,v in PANELS.items()},'grid':GRID_SHA,
            'binaries':{p.name:bench.sha(p) for p in exes.values()},
            'policies':list(POLICIES),'rounds':'all six permutations within each arm, panel and hint',
            'primary':'combined/candidate per-input medians at 72–104, default; compare two disjoint panels',
            'source_sha256':{path.name:bench.sha(path) for path in (Path(__file__),HERE/'shared_scale_build.py',
                HERE/'shared_scale_test.c',HERE/'bench.py',HERE/'tune_study.py',HERE/'fill_runs_study.py')}}
    if a.action=='freeze':
        with out('freeze.json').open('x') as f:
            json.dump(frozen,f,indent=2)
            f.write('\n')
        for panel,seeds in PANELS.items():
            certify_panel(a,out(panel+'-inputs.tsv'),seeds,'shared_scale-'+panel+'-inputs.tsv')
        return
    assert json.loads(out('freeze.json').read_text())==frozen
    if a.action=='measure':
        records=[]
        controls=[]
        products=set()
        for panel in PANELS:
            cases=bench.read_panel(out(panel+'-inputs.tsv'))
            members={r['n_hex'] for r in cases}
            assert not members & products
            products.update(members)
            for hint in POLICIES if panel=='a' else reversed(POLICIES):
                names=NAMES if panel=='a' else NAMES[::-1]
                values,runs=measure(cases,{name:(exes[hint,name],a.grid) for name in names},hint)
                records.extend([(panel,*r) for r in values])
                controls.extend([(panel,*r) for r in runs])
        assert len(records)==9504 and len(controls)==72 and all(row[-2]==0 for row in controls)
        assert all(bench.sha(p)==frozen['binaries'][p.name] for p in exes.values())
        with gzip.open(out('cases.tsv.gz'),'xt') as f:
            writer=csv.writer(f,delimiter='\t',lineterminator='\n')
            writer.writerow(HEADER.split())
            writer.writerows(records)
        bench.write_table(out('runs.tsv'),'panel policy round slot arm verified fallbacks process_ns',controls)
        return
    with gzip.open(out('cases.tsv.gz'),'rt') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    sums=[]
    for panel in PANELS:
        for hint in POLICIES:
            selected=[r for r in rows if r['panel']==panel and r['policy']==hint]
            assert len(selected)==2376
            vals=medians([(hint,r['round'],r['slot'],r['arm'],r['seed'],r['id'],int(r['bits']),
                          int(r['fallback']),int(r['wall_ns']),int(r['cpu_ns'])) for r in selected])
            for x,y in (('combined','candidate'),('stock','candidate'),('stock','combined')):
                sums.extend(paired(panel,hint,x,y,vals))
    bench.write_table(out('summary.tsv'),'panel policy bits inputs reference candidate reference_us candidate_us ratio ci_low ci_high candidate_wins',sums)


if __name__=='__main__':
    main()
