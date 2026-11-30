"""Confirm the 96-bit third-curve stop on a new equal-shape panel."""
import argparse
from collections import defaultdict
import csv
import json
import os
from pathlib import Path
import random
import shutil
import statistics
import subprocess

from curve_cut_build import HERE, digest, replace
from hybrid_range_study import Cert
from hybrid_shape_study import GRID_SHA, SHAPES, draw_candidate_prime, read, write

SEEDS = (1038307, 1038331)
ORDERS = ('GSZV', 'SV GZ'.replace(' ', ''), 'VZSG', 'ZGVS')
# Rows corresponding to 0,1,3,2 / 1,2,0,3 / 2,3,1,0 / 3,0,2,1 with G,S,V,Z.
assert len({(a, b) for s in ORDERS for a, b in zip(s, s[1:])}) == 12
NAMES = {'G':'combined', 'S':'short', 'V':'four', 'Z':'combined'}


def dest(root, suffix):
    return root / ('curve_cut_confirm-' + suffix)


def make_build(a):
    a.out.mkdir()
    commands = json.loads((a.wide / 'build.json').read_text())['commands']
    for name in ('combined', 'short'):
        shutil.copy2(a.build / (name + '.dylib'), a.out / (name + '.dylib'))
    src = replace((HERE / 'curve_cut.rs').read_text(), '(96, 1) => 3,', '(96, 1) => 4,')
    control = a.out / 'four.rs'
    control.write_text(src)
    obj = a.out / 'four.o'
    subprocess.run(['rustc','--edition=2021','--crate-type=lib','--emit=obj','-C','opt-level=3',
                    '-C','panic=abort','-C','no-vectorize-loops','-C','no-vectorize-slp',
                    '-C','target-cpu=generic',control,'-o',obj],check=True)
    args = list(next(c for c in commands if c[-1].endswith('/combined.dylib')))
    i = next(i for i, x in enumerate(args) if x.endswith('/libtifa-root-product.a'))
    args[i:i] = [a.build / 'short/ecm_schedule.c.o', obj]
    args[-1] = a.out / 'four.dylib'
    subprocess.run(args, check=True)
    c = (a.build / 'service.c').read_text()
    c = replace(c, '"short","long"', '"short","four"')
    c = replace(c, 'int load[5]={0};', 'int load[5]={1,1,1,0,0};')
    c = replace(c, 'char hex[200];','char hex[200], code;')
    c = replace(c, 'sscanf(line,"%199s %c",hex,&extra)!=1',
                'sscanf(line," %c %199s %c",&code,hex,&extra)!=2 || !strchr("GSVZ",code)')
    c = replace(c, 'unsigned arm=hybrid?range_route(mpz_sizeinbase(n,2),starts,choices,used):fixed;',
                "unsigned arm=code=='S' ? 1 : code=='V' ? 2 : 0;")
    file = a.out / 'resident.c'
    file.write_text(c)
    args = list(next(c for c in commands if c[-1].endswith('/runner')))
    args[next(i for i,v in enumerate(args) if v.endswith('/hybrid_range_service.c'))] = file
    args[-1] = a.out / 'resident'
    subprocess.run(args, check=True)


def make_inputs(pari):
    cert = Cert(pari)
    result = []
    try:
        for seed in SEEDS:
            for shape in SHAPES:
                bits = 48 if shape == 'balanced' else int(shape[1:])
                for idx in range(64):
                    rng = random.Random(f'cut96:{seed}:{shape}:{idx}')
                    while True:
                        p, q = sorted((draw_candidate_prime(bits, rng), draw_candidate_prime(96-bits, rng)))
                        n = p*q
                        if p < q and n.bit_length() == 96:
                            break
                    assert cert.prime(p) and cert.prime(q)
                    result.append(dict(seed=seed, shape=shape, idx=idx, bits=96,
                                       n_hex=f'{n:x}', p_hex=f'{p:x}', q_hex=f'{q:x}'))
    finally:
        cert.close()
    numbers = {r['n_hex'] for r in result}
    assert len(numbers) == len(result) == 512
    for path in HERE.parent.glob('**/*inputs*.tsv'):
        if path.name == 'curve_cut_confirm-inputs.tsv':
            continue
        with path.open() as f:
            for row in csv.DictReader((s for s in f if not s.startswith('#')), delimiter='\t'):
                n = row.get('n_hex')
                if n:
                    assert format(int(n, 16), 'x') not in numbers, path
    return result


def schedule(records):
    offsets = {}
    for seed in SEEDS:
        for shape in SHAPES:
            g = [r for r in records if int(r['seed']) == seed and r['shape'] == shape]
            assert len(g) == 64
            for i, r in enumerate(random.Random(f'offset:{seed}:{shape}').sample(g, len(g))):
                offsets[r['n_hex']] = i % 4
    seq = []
    for rep in range(4):
        for r in random.Random(1038337 + rep).sample(records, len(records)):
            order = ORDERS[(rep + offsets[r['n_hex']]) % 4]
            seq.extend((rep, i, code, r) for i, code in enumerate(order))
    return seq


def validate(line, row, route):
    n, engine, p, q, fb, ns, split = line.split()
    assert [n, p, q, fb, split, engine] == [row['n_hex'], row['p_hex'], row['q_hex'], '0', '0', route]
    assert int(p, 16)*int(q, 16) == int(n, 16) and int(ns) > 0
    return int(ns)


def get_times(a, inputs, warm):
    seq = [(None, i, mode, r) for r in warm for i, mode in enumerate('GSVZ')]
    seq.extend(schedule(inputs))
    feed = ''.join(f"{m} {r['n_hex']}\n" for _, _, m, r in seq)
    run = subprocess.run([a.out/'resident', a.out, 'combined', a.build/'direct.cfg'],
                         input=feed, text=True, capture_output=True, check=True, timeout=90,
                         env=dict(os.environ, OMP_NUM_THREADS='1', TIFA_TUNING_DIR=str(a.grid.parent)))
    assert not run.stderr
    obs = []
    for (rep, slot, mode, r), line in zip(seq, run.stdout.splitlines(), strict=True):
        ns = validate(line, r, NAMES[mode])
        if rep is not None:
            obs.append(dict(rep=rep, slot=slot, mode=mode, seed=r['seed'], shape=r['shape'],
                            n_hex=r['n_hex'], p_hex=r['p_hex'], q_hex=r['q_hex'], wall_ns=ns))
    assert len(obs) == 8192
    write(dest(a.out,'calls.tsv.gz'), obs[0], obs)


def summary(out):
    by = defaultdict(list)
    labels = {}
    for r in read(dest(out,'calls.tsv.gz')):
        n, mode = r['n_hex'], r['mode']
        by[n,mode].append(int(r['wall_ns']))
        labels[n] = (int(r['seed']), r['shape'])
    assert len(labels) == 512 and len(by) == 2048 and all(len(t)==4 for t in by.values())
    med = {k:statistics.median(ts)/1000 for k,ts in by.items()}
    rows = []
    for group in ('all', *SHAPES, *(str(s) for s in SEEDS)):
        cells = defaultdict(list)
        for n, (seed, shape) in labels.items():
            if group in ('all', shape, str(seed)):
                cells[seed,shape].append(n)
        parts = [sorted(g) for g in cells.values()]
        assert parts and all(len(g)==64 for g in parts)
        flat = sum(parts, [])
        rng = random.Random(1038353)
        draws = [[n for g in parts for n in rng.choices(g,k=len(g))] for _ in range(2000)]
        for x, y in [('G','S'), ('V','S'), ('G','V'), ('G','Z')]:
            a = {n:med[n,x] for n in flat}
            b = {n:med[n,y] for n in flat}
            ratios = sorted(sum(a[n] for n in d) / sum(b[n] for n in d) for d in draws)
            t, u = statistics.mean(a.values()), statistics.mean(b.values())
            rows.append(dict(group=group,n=len(flat),baseline=x,candidate=y,baseline_us=f'{t:.3f}',
                             candidate_us=f'{u:.3f}',ratio=f'{t/u:.6f}',lo95=f'{ratios[49]:.6f}',
                             hi95=f'{ratios[1949]:.6f}',wins=sum(a[n]>b[n] for n in flat)))
    write(dest(out, 'summary.tsv'), rows[0], rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('freeze','measure','summary'))
    for k in ('build','wide','grid','pari','out'):
        p.add_argument(k,type=lambda s:Path(s).resolve())
    a = p.parse_args()
    assert digest(a.grid) == GRID_SHA
    if a.action == 'freeze':
        make_build(a)
        labels = make_inputs(a.pari)
        write(dest(a.out,'inputs.tsv'), labels[0], labels)
    original = read(HERE/'curve_cut-inputs.tsv')
    warm = [next(r for r in original if r['bits']=='96' and r['shape']==s) for s in SHAPES]
    pin = dict(seeds=SEEDS, shapes=SHAPES, per_seed_shape=64, modes=NAMES, orders=ORDERS,
               repetitions=4, software={k:digest(a.out/k) for k in ('combined.dylib','short.dylib','four.dylib','resident','resident.c')},
               native_build=digest(a.build/'build.json'), grid=GRID_SHA, source=digest(Path(__file__)),
               panel=digest(dest(a.out,'inputs.tsv')), warm=[r['n_hex'] for r in warm],
               primary='all 512 equal-shape general/3-curve ratio of means of per-input medians; 95% paired bootstrap stratifies by seed and shape',
               secondary='seed and shape separately; general vs mirrored label, patched 4 vs 3, direct general vs patched 4')
    if a.action == 'freeze':
        dest(a.out,'freeze.json').write_text(json.dumps(pin,indent=2)+'\n')
        return
    assert json.loads(dest(a.out,'freeze.json').read_text()) == json.loads(json.dumps(pin))
    if a.action == 'measure':
        get_times(a, read(dest(a.out,'inputs.tsv')), warm)
    else:
        summary(a.out)


if __name__ == '__main__':
    main()
