"""Freeze, time and audit lazy native Jacobi selection on two fresh balanced panels."""
import argparse
import collections
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import bench
from ext_study import payload
from fill_runs_study import certify_panel
from joint_holdout import GRID_SHA
from tune_study import measure, medians, paired

HERE=Path(__file__).resolve().parent
SEEDS={'a':(492211,492233),'b':(492241,492253)}
NAMES=('stock','combined','candidate')
HEADER='panel policy round slot arm seed id bits fallback wall_ns cpu_ns'


def run_log(exe,rows,grid):
    with tempfile.TemporaryDirectory() as work:
        r=subprocess.run([exe.resolve()],input=payload(rows),capture_output=True,text=True,check=True,cwd=work,
            env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(grid.resolve().parent)))
    got=csv.DictReader(io.StringIO(r.stdout),delimiter='\t')
    for expected,actual in zip(rows,got,strict=True):
        assert all(actual[k]==expected[k] for k in bench.FIELDS) and actual['fallback']=='0'
    groups=collections.defaultdict(list)
    pending={}
    for line in r.stderr.splitlines():
        tag,h,*fields=line.split()
        n=int(h,16)
        if tag=='P':
            size,pick=map(int,fields)
            assert n%4==1 and n not in pending and size>2 and 0<=pick<size
            pending[n]=(size,pick)
        else:
            assert tag=='G'
            step,idx,g=map(int,fields)
            if step==0:
                assert idx==0
                groups[n].append((pending.pop(n,(0,0)),[]))
            seq=groups[n][-1][1]
            assert len(seq)==step and n%g==0
            seq.append((idx,g))
    assert not pending
    return groups


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('freeze','measure','summary','audit'))
    for key in ('build','grid','pari','prefix'):
        ap.add_argument(key,type=Path)
    a=ap.parse_args()
    assert a.grid.name=='siqs.tuning' and bench.sha(a.grid)==GRID_SHA
    def out(suffix):
        return Path(str(a.prefix)+'-'+suffix)
    pins={'seeds':{k:list(v) for k,v in SEEDS.items()},'grid_sha256':GRID_SHA,'policy':'general, one thread',
          'binaries':{n:bench.sha(a.build/n) for n in (*NAMES,'combined-logged','candidate-logged')},
          'source':{n:bench.sha(HERE/n) for n in ('dependency_order.rs','dependency_order.c','dependency_order_build.py',
              'dependency_order_study.py','bench.py','tune_study.py','fill_runs_study.py')},
          'orders':'all six permutations; reversed initial order on panel B',
          'primary':'combined / candidate mean of per-input medians at 72–104 bits'}
    if a.action=='freeze':
        with out('freeze.json').open('x') as f:
            json.dump(pins,f,indent=2)
            f.write('\n')
        for panel,seeds in SEEDS.items():
            certify_panel(a,out(panel+'-inputs.tsv'),seeds,'dependency_order-'+panel+'-inputs.tsv')
        return
    assert json.loads(out('freeze.json').read_text())==pins
    panels={p:bench.read_panel(out(p+'-inputs.tsv')) for p in SEEDS}
    assert len({r['n_hex'] for rows in panels.values() for r in rows})==264
    if a.action=='audit':
        report=[]
        for panel,rows in panels.items():
            native=run_log(a.build/'combined-logged',rows,a.grid)
            tested=run_log(a.build/'candidate-logged',rows,a.grid)
            assert native.keys()==tested.keys()
            for r in rows:
                n=int(r['n_hex'],16)
                labels={int(r[k],16) for k in ('p_hex','q_hex')}
                for k,(standard,actual) in enumerate(zip(native.get(n,[]),tested.get(n,[]),strict=True)):
                    old=standard[1]
                    (size,pick),new=actual
                    if size:
                        assert old[0][1] in (1,n) and n%4==1
                    if pick:
                        assert new[1][0]==pick and new[1][1] in labels
                        assert new[1] in old and new[0]==old[0]
                    else:
                        assert new==old
                    report.append([panel,r['bits'],r['n_hex'],k,len(old),len(new),
                                   size,pick,int(pick>1),new[-1][1]])
        bench.write_table(out('audit.tsv'),'panel bits n_hex entry native_tries new_tries inspected_basis positive_index reordered final_gcd',report)
        return
    if a.action=='measure':
        all_rows=[]
        all_runs=[]
        for panel,rows in panels.items():
            order=NAMES if panel=='a' else NAMES[::-1]
            data,runs=measure(rows,{k:((a.build/k).resolve(),a.grid) for k in order},'default')
            all_rows.extend([(panel,*r) for r in data])
            all_runs.extend([(panel,*r) for r in runs])
        assert len(all_rows)==4752 and len(all_runs)==36 and all(r[-2]==0 for r in all_runs)
        assert all(bench.sha(a.build/k)==v for k,v in pins['binaries'].items())
        with gzip.open(out('cases.tsv.gz'),'xt') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow(HEADER.split())
            w.writerows(all_rows)
        bench.write_table(out('runs.tsv'),'panel policy round slot arm verified fallbacks process_ns',all_runs)
        return
    with gzip.open(out('cases.tsv.gz'),'rt') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    results=[]
    for panel in SEEDS:
        vals=medians([('default',r['round'],r['slot'],r['arm'],r['seed'],r['id'],int(r['bits']),
                      int(r['fallback']),int(r['wall_ns']),int(r['cpu_ns'])) for r in rows if r['panel']==panel])
        for ref,candidate in (('combined','candidate'),('stock','candidate'),('stock','combined')):
            results.extend(paired(panel,'default',ref,candidate,vals))
    bench.write_table(out('summary.tsv'),'panel policy bits inputs reference candidate reference_us candidate_us ratio ci_low ci_high candidate_wins',results)


if __name__=='__main__':
    main()
