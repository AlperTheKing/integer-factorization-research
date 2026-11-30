"""Specialize the verified Rust throughput harness for the 40-input wider holdout."""
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path
import shutil
import statistics
import subprocess
from bench import write_table

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'throughput.rs'
PANEL = HERE / 'wide-inputs.tsv'
BUILD_FLAGS = ['--edition=2021', '-O', '-C', 'target-cpu=generic', '-C', 'no-vectorize-loops',
               '-C', 'no-vectorize-slp']
BATCHES = 8


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def change(src, old, new):
    if src.count(old) != 1:
        raise ValueError(f'unexpected Rust harness anchor: {old}')
    return src.replace(old, new)


def build(dir):
    if digest(SOURCE) != 'ac462ded8e5ac53ca40ddf362423122523824d531f5afb40124f0dd0a119bd5c':
        raise ValueError('original throughput.rs changed')
    if digest(PANEL) != 'b2b7c938988564a1e232fcfcc4b67ec74accdec593c5a3a894ee1d70552d47ca':
        raise ValueError('wide holdout changed')
    src=SOURCE.read_text()
    edits=[
        ('tail-holdout2-inputs.tsv','wide-inputs.tsv'),
        ('assert_eq!(shard.len() * workers, 132);','assert_eq!(shard.len(), (rows.len()+workers-1-w)/workers);'),
        ('assert_eq!(rows.len(), 132);', 'assert_eq!(rows.len(), 40);'),
        ('for (round, order) in ORDER.iter().enumerate() {','''for round in 0..8 {
        let mut order = ORDER[round % 4];
        if round >= 4 { order.reverse(); }'''),
        ('47 * round % 132','47 * round % rows.len()'),
        ('["stock", "merged"]','["stock", "combined"]'),
        ('132e9 / ns as f64', 'rows.len() as f64 * 1e9 / ns as f64'),
        ('{tag}\\t132\\t{flint}', '{tag}\\t40\\t{flint}'),
        ('{HEADER}\\tfallback"', '{HEADER}\\tfallback\\twall_ns\\tcpu_ns"'),
        ('writeln!(records, "{prefix}\\t{}\\t{fallback}", actual.join("\\t")).unwrap();',
         '''let wall: u64 = result[index("wall_ns")].parse().unwrap();
        let cpu: u64 = result[index("cpu_ns")].parse().unwrap();
        assert!(wall > 0 && cpu > 0);
        writeln!(records, "{prefix}\\t{}\\t{fallback}\\t{wall}\\t{cpu}", actual.join("\\t")).unwrap();'''),
    ]
    for old,new in edits:
        src=change(src,old,new)
    dir.mkdir()
    shutil.copy(PANEL,dir/PANEL.name)
    file=dir/'wide_batch.rs'
    file.write_text(src)
    subprocess.run(['rustc',*BUILD_FLAGS,file,'-o',dir/'throughput'],check=True)


def summary(a):
    def rows(file):
        with file.open() as f:
            return list(csv.DictReader(f,delimiter='\t'))
    groups=collections.defaultdict(list)
    times=collections.defaultdict(list)
    obs=rows(a.batches)
    factors=rows(a.factors)
    assert len(obs)==32 and len(factors)==1280
    for r in obs:
        assert int(r['verified'])==40
        groups[r['engine'],int(r['workers'])].append(int(r['batch_wall_ns']))
    positions=collections.Counter((r['engine'],r['workers'],r['position']) for r in obs)
    assert len(positions)==16 and set(positions.values())=={2}
    labels={r['n_hex']:(r['p_hex'],r['q_hex']) for r in rows(PANEL)}
    for r in factors:
        assert labels[r['n_hex']]==(r['p_hex'],r['q_hex'])
        assert int(r['p_hex'],16)*int(r['q_hex'],16)==int(r['n_hex'],16)
        times[r['engine'],int(r['workers']),r['n_hex']].append(int(r['wall_ns']))
    assert len(times)==160 and all(len(v)==8 for v in times.values())
    for arm in groups.values():
        assert len(arm)==8
    stats=[]
    for engine in ('stock','combined'):
        for workers in (1,6):
            ns=statistics.median(groups[engine,workers])
            baseline=statistics.median(groups['stock',workers])
            serial=statistics.median(groups[engine,1])
            lat=[statistics.median(times[engine,workers,n]) for n in labels]
            wins=sum(x>y for x,y in zip(groups['stock',workers],groups['combined',workers],strict=True))
            stats.append([engine,workers,8,40,f'{ns/1e6:.3f}',f'{40e9/ns:.3f}',f'{baseline/ns:.5f}',
                          f'{serial/ns:.5f}',f'{statistics.mean(lat)/1e3:.3f}',wins])
    write_table(a.summary,'engine workers rounds inputs_per_batch median_batch_ms inputs_per_s stock_div_arm own_1w_div_arm mean_perinput_median_wall_us combined_batch_wins',stats)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    b=sub.add_parser('build')
    b.add_argument('dir',type=Path)
    for name in ('freeze','time'):
        p=sub.add_parser(name)
        for k in ('stock','combined','harness','freeze'):
            p.add_argument(k,type=Path)
        if name=='time':
            for k in ('batches','factors'):
                p.add_argument(k,type=Path)
    p=sub.add_parser('summarize')
    for k in ('batches','factors','summary'):
        p.add_argument(k,type=Path)
    a=parser.parse_args()
    if a.cmd=='build':
        build(a.dir)
        return
    if a.cmd=='summarize':
        summary(a)
        return
    pin={k:digest(getattr(a,k)) for k in ('stock','combined','harness')}
    pin.update(study=digest(Path(__file__)),panel=digest(PANEL),rounds=BATCHES)
    if a.cmd=='freeze':
        with a.freeze.open('x') as f:
            json.dump(pin,f,indent=2)
            f.write('\n')
        return
    assert json.loads(a.freeze.read_text())==pin and not a.factors.exists()
    with a.batches.open('x') as out:
        subprocess.run([a.harness.resolve(),a.stock.resolve(),a.combined.resolve(),a.factors.resolve()],stdout=out,check=True)
    assert all(digest(getattr(a,k))==pin[k] for k in ('stock','combined','harness'))


if __name__=='__main__':
    main()
