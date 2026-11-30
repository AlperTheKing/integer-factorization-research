"""Test the retained 0.5.2 and stock general services with one and six independent processes."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
import os
from pathlib import Path
import random
import shutil
import statistics
import subprocess

from bench import sha, write_table
from joint_holdout import GRID_SHA
from wide_batch import BUILD_FLAGS, change

HERE=Path(__file__).resolve().parent
ORIGINAL=HERE/'throughput.rs'
ROUNDS=16
PANELS={p:HERE/f'moment_pair-{p}-inputs.tsv' for p in ('a','b')}


def build(dir):
    dir.mkdir()
    assert sha(ORIGINAL)=='ac462ded8e5ac53ca40ddf362423122523824d531f5afb40124f0dd0a119bd5c'
    code=ORIGINAL.read_text()
    edits=[
        ('const INPUT: &str = include_str!("tail-holdout2-inputs.tsv");',''),
        ('args.len(),\n        3,','args.len(),\n        5,'),
        ('throughput STOCK_BALANCED MERGED_BALANCED FACTOR_OUTPUT.tsv','combined_batch100 STOCK COMBINED OUTPUT PANEL GRID'),
        ('let mut lines = INPUT.lines();','let input = fs::read_to_string(&args[3]).unwrap();\n    let mut lines=input.lines();'),
        ('assert_eq!(shard.len() * workers, 132);','assert_eq!(shard.len(), (rows.len() + workers - 1 - w) / workers);'),
        ('assert_eq!(rows.len(), 132);','assert_eq!(rows.len(),100);'),
        ('fs::create_dir(&tuning).unwrap();','fs::create_dir(&tuning).unwrap();\n    fs::copy(&args[4],tuning.join("siqs.tuning")).unwrap();'),
        ('fs::remove_dir(tuning).unwrap();','fs::remove_file(tuning.join("siqs.tuning")).unwrap();\n    fs::remove_dir(tuning).unwrap();'),
        ('for (round, order) in ORDER.iter().enumerate() {','''for round in 0..16 {
        let mut order = ORDER[round % 4];
        if (round/4) % 2 == 1 { order.reverse(); }'''),
        ('47 * round % 132','47 * round % rows.len()'),
        ('["stock", "merged"]','["stock", "combined"]'),
        ('132e9 / ns as f64','rows.len() as f64 * 1e9 / ns as f64'),
        ('{tag}\\t132\\t{flint}','{tag}\\t100\\t{flint}'),
        ('{HEADER}\\tfallback"','{HEADER}\\tfallback\\twall_ns\\tcpu_ns"'),
        ('writeln!(records, "{prefix}\\t{}\\t{fallback}", actual.join("\\t")).unwrap();',
         '''let wall: u64=result[index("wall_ns")].parse().unwrap();
        let cpu: u64=result[index("cpu_ns")].parse().unwrap();
        assert!(wall>0 && cpu>0);
        writeln!(records, "{prefix}\\t{}\\t{fallback}\\t{wall}\\t{cpu}", actual.join("\\t")).unwrap();''')]
    for old,new in edits:
        code=change(code,old,new)
    src=dir/'combined_batch100.rs'
    src.write_text(code)
    subprocess.run(['rustc',*BUILD_FLAGS,src,'-o',dir/'throughput'],check=True)


def interval(samples, numerator, denominator, strata=False):
    rng=random.Random(908801)
    stat=statistics.mean if strata else statistics.median
    def calc(vals):
        x=[v[numerator] for v in vals]
        y=[v[denominator] for v in vals] if denominator is not None else []
        return stat(x)/stat(y) if y else stat(x)
    center=calc([item for s in samples for item in s])
    boot=sorted(calc([rng.choice(s) for s in samples for _ in s]) for _ in range(4000))
    return tuple(round(x,5) for x in (center,boot[99],boot[3899]))


def summary(output):
    groups,latency=defaultdict(dict),defaultdict(list)
    with output('runs.tsv').open() as f:
        for r in csv.DictReader(f,delimiter='\t'):
            assert int(r['flint_fallback'])==0 and int(r['verified'])==100
            groups[r['panel'],r['engine'],int(r['workers'])][int(r['round'])]=int(r['batch_wall_ns'])/1e6
    with gzip.open(output('factors.tsv.gz'),'rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            assert r['fallback']=='0'
            if r['workers']=='1':
                latency[r['panel'],r['engine'],r['bits'],r['n_hex']].append(int(r['wall_ns'])/1000)
    observations=[]
    for panel in PANELS:
        keys=[(e,w) for w in (1,6) for e in ('stock','combined')]
        values=[[groups[panel,*k][rnd] for k in keys] for rnd in range(ROUNDS)]
        for i,(engine,workers) in enumerate(keys):
            center,lo,hi=interval([values],i,None)
            observations.append((panel,f'{engine}_{workers}w_ms','ms',center,lo,hi))
            observations.append((panel,f'{engine}_{workers}w_throughput','inputs/s',round(1e5/center,2),
                                 round(1e5/hi,2),round(1e5/lo,2)))
        for title,x,y in [('stock_1w_over_6w',0,2),('combined_1w_over_6w',1,3),
                          ('stock_over_combined_1w',0,1),('stock_over_combined_6w',2,3)]:
            observations.append((panel,title,'ratio',*interval([values],x,y)))
        with PANELS[panel].open() as f:
            rows=list(csv.DictReader(f,delimiter='\t'))
        strata=[]
        for bits in range(100,105):
            group=[]
            for r in rows:
                if int(r['bits'])!=bits:
                    continue
                pair=[latency[(panel,e,r['bits'],r['n_hex'])] for e in ('stock','combined')]
                assert len(pair[0])==len(pair[1])==ROUNDS
                group.append(tuple(map(statistics.median,pair)))
            assert len(group)==20
            strata.append(group)
        for name,i,j in [('stock_1w_latency',0,None),('combined_1w_latency',1,None),('stock_over_combined_latency',0,1)]:
            observations.append((panel,name,'ratio' if j is not None else 'us',*interval(strata,i,j,True)))
    write_table(output('summary.tsv'),'panel metric units estimate lo95 hi95',observations)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('step',choices=('build','freeze','time','summary'))
    for name in ('services','grid','build','prefix'):
        p.add_argument(name,type=lambda x:Path(x).resolve())
    a=p.parse_args()
    def output(name):
        return Path(str(a.prefix)+'-'+name)
    if a.step=='build':
        return build(a.build)
    if a.step=='summary':
        return summary(output)
    prior=json.loads((HERE/'moment_pair-freeze.json').read_text())
    arms=[a.services/f'{arm}-default' for arm in ('stock','combined')]
    for prog in arms:
        assert sha(prog)==prior['artifacts'][prog.name]
    assert sha(a.grid)==GRID_SHA and a.grid.name=='siqs.tuning'
    harness=a.build/'throughput'
    frozen=dict(services={p.name:sha(p) for p in arms},harness=sha(harness),study=sha(Path(__file__)),
                panels={tag:sha(path) for tag,path in PANELS.items()},grid=GRID_SHA,rounds=ROUNDS,
                orders='ABDC BCAD CDBA DACB, then their reversals, complete eight-round block repeated twice; A=stock/1 B=combined/1 C=stock/6 D=combined/6',
                batch='100 inputs, process launch and collection included; verify all labels and zero fallback',
                intervals='4000 paired bootstrap over rounds for batch medians and ratios; stratify 100 per-input one-worker latency medians by bit width')
    if a.step=='freeze':
        with output('freeze.json').open('x') as f:
            json.dump(frozen,f,indent=2)
            f.write('\n')
        return
    assert json.loads(output('freeze.json').read_text())==frozen
    with output('runs.tsv').open('x') as results,gzip.open(output('factors.tsv.gz'),'xt') as factors:
        for idx,(panel,inputs) in enumerate(PANELS.items()):
            tmp=a.build/f'{panel}-factors.tsv'
            proc=subprocess.run([harness,*arms,tmp,inputs,a.grid],capture_output=True,text=True,check=True)
            assert not proc.stderr
            for dest,lines in [(results,proc.stdout.splitlines()),(factors,tmp.read_text().splitlines())]:
                if not idx:
                    dest.write('panel\t'+lines[0]+'\n')
                dest.writelines(panel+'\t'+r+'\n' for r in lines[1:])
                assert len(lines)==1+ROUNDS*4*(1 if dest is results else 100)
            obs=list(csv.DictReader(proc.stdout.splitlines(),delimiter='\t'))
            cells=Counter((r['engine'],r['workers'],r['position']) for r in obs)
            assert len(cells)==16 and set(cells.values())=={ROUNDS//4}
            assert all(r['flint_fallback']=='0' and r['verified']=='100' for r in obs)


if __name__=='__main__':
    main()
