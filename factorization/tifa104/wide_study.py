"""Three-arm, position-balanced holdout comparing the wider fill table with both controls."""
import argparse
import collections
import csv
import itertools
import json
import statistics
import tempfile
import time
from pathlib import Path
from random import Random
from unittest.mock import patch

import bench
import ext_study as ext

HERE = Path(__file__).resolve().parent
SEEDS = (132853, 132859)
ENGINES = ('stock', 'merged', 'wide')
ORDERS = tuple(itertools.permutations(ENGINES))
COMPARISONS = ('merged', 'stock')
CHECKED_PANEL = HERE / 'wide-inputs.tsv'


def freeze_info(exes):
    return dict(
        seeds=SEEDS, widths=ext.WIDTHS, records_per_seed_per_width=ext.PER_SEED,
        permutations=ORDERS, reference_engines=COMPARISONS,
        order_policy='alternate forward/reverse and rotate by 47 times the round index',
        primary='mean of per-input median wall_ns, merged / wide, all five equally weighted widths',
        interval='4000 paired input bootstrap samples stratified by width, order indices 99 and 3899',
        executable_sha256={k:bench.sha(v) for k,v in exes.items()},
        source_sha256={p.name:bench.sha(p) for p in (Path(__file__), Path(ext.__file__), Path(bench.__file__))})


def verify_disjoint(panel, expected):
    labels = {r['n_hex'] for r in expected}
    for other in HERE.parent.glob('**/*inputs*.tsv'):
        if other.resolve() in (panel.resolve(), CHECKED_PANEL.resolve()):
            if other.read_text() != ext.payload(expected):
                raise ValueError(f'known manifest differs from the frozen sampler: {other}')
            continue
        with other.open() as f:
            old = csv.DictReader((s for s in f if not s.startswith('#')), delimiter='\t')
            if old.fieldnames and 'n_hex' in old.fieldnames:
                if any(r['n_hex'].lower().removeprefix('0x') in labels for r in old):
                    raise ValueError(f'input overlaps another panel: {other}')


def summaries(casefile, rows):
    paired = collections.defaultdict(list)
    with casefile.open() as f:
        for r in csv.DictReader(f, delimiter='\t'):
            paired[r['n_hex'],r['engine']].append(int(r['wall_ns']))
    assert len(paired)==len(rows)*len(ENGINES) and all(len(x)==len(ORDERS) for x in paired.values())
    by_width=collections.defaultdict(list)
    for r in rows:
        by_width[int(r['bits'])].append({engine:statistics.median(paired[r['n_hex'],engine]) for engine in ENGINES})
    for ref in COMPARISONS:
        for widths in [*( (b,) for b in ext.WIDTHS), ext.WIDTHS]:
            groups=[by_width[b] for b in widths]
            sample=list(itertools.chain.from_iterable(groups))
            avg_a=statistics.mean(v[ref] for v in sample)
            avg_b=statistics.mean(v['wide'] for v in sample)
            rng=Random(337147+sum(widths))
            bootstrap=[]
            for _ in range(4000):
                draw=[rng.choice(g) for g in groups for _ in g]
                bootstrap.append(sum(v[ref] for v in draw)/sum(v['wide'] for v in draw))
            bootstrap.sort()
            yield [ref,'wide',str(widths[0]) if len(widths)==1 else '112-128',len(sample),
                   f'{avg_a/1000:.3f}',f'{avg_b/1000:.3f}',f'{avg_a/avg_b:.5f}',
                   f'{bootstrap[99]:.5f}', f'{bootstrap[3899]:.5f}',sum(v[ref]>v['wide'] for v in sample)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['freeze','generate','time','summarize'])
    for name in (*ENGINES,'pari','prefix'):
        parser.add_argument(name,type=Path)
    a=parser.parse_args()
    def file(suffix):
        return a.prefix.with_name(a.prefix.name+suffix)
    exes={k:getattr(a,k).resolve() for k in ENGINES}
    pin=json.dumps(freeze_info(exes),indent=2)+'\n'
    frozen=file('-freeze.json')
    if a.action=='freeze':
        with frozen.open('x') as f:
            f.write(pin)
        print(bench.sha(frozen))
        return
    if frozen.read_text()!=pin:
        raise ValueError('study settings, programs or binaries differ from the freeze')
    with patch.object(ext,'SEEDS',SEEDS):
        rows=ext.generate(a.pari)
    manifest=file('-inputs.tsv')
    verify_disjoint(manifest,rows)
    if a.action=='generate':
        if not manifest.exists():
            with manifest.open('x') as f:
                f.write(ext.payload(rows))
        elif manifest.read_text()!=ext.payload(rows):
            raise ValueError('existing output manifest differs from verified generator')
        return
    if manifest.read_text()!=ext.payload(rows):
        raise ValueError('the manifest differs from regenerated PARI-certified records')
    if a.action=='summarize':
        bench.write_table(file('-summary.tsv'),'reference candidate bits inputs reference_us wide_us reference_div_wide ci_low ci_high wide_wins',
                          summaries(file('-cases.tsv'),rows))
        return
    cases,runs=[],[]
    with tempfile.TemporaryDirectory() as work:
        for rep,order in enumerate(ORDERS):
            seq=rows[::-1] if rep%2 else rows[:]
            shift=47*rep%len(seq)
            seq=seq[shift:]+seq[:shift]
            for slot,engine in enumerate(order):
                begin=time.monotonic_ns()
                answers,err=ext.call(exes[engine], seq, work)
                outer=time.monotonic_ns()-begin
                if err:
                    raise ValueError(f'{engine} wrote to stderr: {err}')
                runs.append([rep,slot,engine,len(answers),sum(int(r['fallback']) for r in answers),outer])
                for j,r in enumerate(answers):
                    cases.append([rep,slot,engine,j,*[r[k] for k in bench.FIELDS],r['fallback'],r['wall_ns'],r['cpu_ns']])
    if json.dumps(freeze_info(exes),indent=2)+'\n'!=pin:
        raise ValueError('frozen artifacts changed during the run')
    bench.write_table(file('-cases.tsv'),'round order engine seq '+' '.join(bench.FIELDS)+' fallback wall_ns cpu_ns',cases)
    bench.write_table(file('-runs.tsv'),'round order engine verified fallbacks launch_validate_ns',runs)


if __name__=='__main__':
    main()
