"""Compare the frozen official grid with a copy enabling single-large-prime matching in every row."""
import argparse
import collections
import csv
import gzip
import io
import json
import os
from pathlib import Path
from random import Random
import statistics
import subprocess
import tempfile
import time

from bench import FIELDS, sha, write_table
from ext_study import payload

HERE=Path(__file__).resolve().parent
PANEL=HERE/'joint_holdout-inputs.tsv'
GRID=HERE/'tune-grid.tuning'
WIDTHS=(72,80,88,96,104)
ARMS=('grid','lp-all')
ROUNDS=8


def tables():
    text=GRID.read_text()
    assert sha(GRID)=='1343631adb817a7999b7786723111bb188d3c6eeb0cbc17d6300ccb7ef852013'
    copy=[]
    columns=None
    changes=[]
    for line in text.splitlines():
        if line.startswith('columns: '):
            columns=line.split()[1:]
        if line and line[0].isdigit():
            values=line.split()
            assert columns and len(columns)==len(values)
            flag=columns.index('use_large_primes')
            if values[flag]=='0':
                changes.append(int(values[0]))
            assert values[flag] in ('0','1')
            values[flag]='1'
            line=' '.join(values)
        copy.append(line)
    assert changes==[72,76,80,84,88,92]
    return {ARMS[0]:text,ARMS[1]:'\n'.join(copy)+'\n'}


def probe(prog,paths):
    records=[]
    configs={}
    for arm,path in paths.items():
        env=dict(os.environ,TIFA_TUNING_DIR=str(path.parent.resolve()))
        run=subprocess.run([prog,arm],env=env,capture_output=True,text=True,check=True)
        assert not run.stderr
        for line in run.stdout.splitlines():
            name,bits,loaded,*values=line.split()
            assert name==arm and loaded=='1' and len(values)==7
            configs[arm,int(bits)]=list(map(int,values))
            records.append([arm,bits,loaded,*values])
    assert len(configs)==66
    for bits in range(72,105):
        before=configs['grid',bits].copy()
        before[5]=1
        assert before==configs['lp-all',bits]
    assert [configs['grid',b][5] for b in WIDTHS]==[0,0,0,1,1]
    return records


def freeze(a,paths):
    prior=json.loads((HERE/'joint_holdout-freeze.json').read_text())
    assert sha(a.service)==prior['engine_sha256']['joint']
    assert sha(PANEL)=='e7fb1f845640482d6a0c904735778459ae47b2aaff884e83cccffaaf6d2e2092'
    return dict(service=sha(a.service), probe=sha(a.probe), panel=sha(PANEL),
                study=sha(Path(__file__)),tables={k:sha(v) for k,v in paths.items()},rounds=ROUNDS,
                widths=WIDTHS,endpoint='mean per-input median wall_ns; grid / lp-all; 4000 paired resamples within width',
                order='AB BA alternating; every other round reverse, rotate left 47*r; existing joint narrow cohort')


def summaries(rows):
    by=collections.defaultdict(list)
    for r in rows:
        by[int(r[5]),r[6],r[2]].append(r[-2])
    assert len(by)==80 and all(len(v)==ROUNDS for v in by.values())
    for ws in [*((b,) for b in WIDTHS),WIDTHS,WIDTHS[:3],WIDTHS[3:]]:
        groups=[]
        for b in ws:
            cases=sorted(n for b0,n,arm in by if b0==b and arm=='grid')
            groups.append([tuple(statistics.median(by[b,n,arm]) for arm in ARMS) for n in cases])
        sample=sum(groups,[])
        old,new=map(statistics.mean,zip(*sample))
        rng=Random(740803+sum(ws))
        rr=[]
        for _ in range(4000):
            x,y=map(sum,zip(*(rng.choice(g) for g in groups for _ in g)))
            rr.append(x/y)
        rr.sort()
        name=str(ws[0]) if len(ws)==1 else f'{ws[0]}-{ws[-1]}'
        yield [name,len(sample),f'{old/1000:.3f}',f'{new/1000:.3f}',f'{old/new:.5f}',
               f'{rr[99]:.5f}',f'{rr[3899]:.5f}',sum(x>y for x,y in sample)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','time'))
    for name in ('service','probe','work','prefix'):
        parser.add_argument(name,type=Path)
    a=parser.parse_args()
    a.service=a.service.resolve();a.probe=a.probe.resolve()
    table_map=tables()
    paths={arm:(a.work/arm/'siqs.tuning').resolve() for arm in ARMS}
    def file(name):
        return a.prefix.with_name(a.prefix.name+'-'+name)
    if a.action=='prepare':
        a.work.mkdir()
        for arm,text in table_map.items():
            path=paths[arm];path.parent.mkdir();path.write_text(text)
        checked=probe(a.probe,paths)
        write_table(file('probe.tsv'),'arm bits loaded factor_base half_width threshold trial_primes extra_relations single_lp extra_a',checked)
        with file('freeze.json').open('x') as f:
            json.dump(freeze(a,paths),f,indent=2)
            f.write('\n')
        return
    assert all(paths[k].read_text()==v for k,v in table_map.items())
    assert json.loads(file('freeze.json').read_text())==json.loads(json.dumps(freeze(a,paths)))
    probe(a.probe,paths)
    with PANEL.open() as data:
        panel=[r for r in csv.DictReader(data,delimiter='\t') if int(r['bits']) in WIDTHS]
    assert len(panel)==len({r['n_hex'] for r in panel})==40
    assert collections.Counter(int(r['bits']) for r in panel)==dict.fromkeys(WIDTHS,8)
    for r in panel:
        p,q,n=(int(r[k],16) for k in ('p_hex','q_hex','n_hex'))
        assert p<q and p*q==n and n.bit_length()==int(r['bits'])
    cases=[];runs=[]
    with tempfile.TemporaryDirectory() as empty:
        for rep in range(ROUNDS):
            seq=panel[::-1] if rep%2 else panel[:]
            shift=47*rep%len(seq);seq=seq[shift:]+seq[:shift]
            data=payload(seq)
            for slot,arm in enumerate(ARMS[::-1] if rep%2 else ARMS):
                env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(paths[arm].parent))
                start=time.monotonic_ns()
                run=subprocess.run([a.service],input=data,text=True,capture_output=True,check=True,
                                   cwd=empty,env=env,timeout=90)
                elapsed=time.monotonic_ns()-start
                assert not run.stderr
                outputs=list(csv.DictReader(io.StringIO(run.stdout),delimiter='\t'))
                nf=0
                for expected,r in zip(seq,outputs,strict=True):
                    assert all(expected[k]==r[k] for k in FIELDS) and r['method']=='tifa'
                    fallback,wall,cpu=(int(r[k]) for k in ('fallback','wall_ns','cpu_ns'))
                    assert fallback in (0,1) and min(wall,cpu)>0
                    nf+=fallback
                    cases.append([rep,slot,arm,r['seed'],r['id'],r['bits'],r['n_hex'],fallback,wall,cpu])
                runs.append([rep,slot,arm,len(outputs),nf,elapsed])
    assert json.loads(file('freeze.json').read_text())==json.loads(json.dumps(freeze(a,paths)))
    with gzip.open(file('cases.tsv.gz'),'xt') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow('round slot arm seed id bits n_hex fallback wall_ns cpu_ns'.split())
        out.writerows(cases)
    write_table(file('runs.tsv'),'round slot arm verified fallbacks process_ns',runs)
    write_table(file('summary.tsv'),'bits inputs grid_us lp_all_us grid_div_lp_all ci_low ci_high lp_all_wins',summaries(cases))


if __name__=='__main__':
    main()
