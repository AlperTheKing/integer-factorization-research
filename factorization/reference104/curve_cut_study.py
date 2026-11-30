"""Choose a partial-curve cap by width, then compare complete blinded calls."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import statistics
from unittest.mock import patch

import hybrid_shape_study as base
from curve_cut_build import ARMS, HERE, digest

CANDIDATES = ('combined', 'short', 'long', 'sieve')
SEEDS = dict(test_a=1016821, test_b=1016843, warm=1016861)


def save(path, rows):
    base.write(path, rows[0].keys(), rows)


def select(destination):
    medians = base.medians(base.read(destination('train-cases.tsv.gz')))
    scores = []
    choices = []
    for width in base.WIDTHS:
        times = {m: statistics.mean(t for (w, _, arm, _), t in medians.items()
                                    if w == width and arm == m) for m in ARMS}
        best = min(CANDIDATES, key=times.get)
        choices.append(best)
        scores.extend(dict(bits=width, method=m, mean_us=f'{value:.3f}', picked=best)
                      for m, value in times.items())
    cfg = ''.join(f'{w} {ARMS.index(arm)}\n' for w, arm in zip((0, *base.WIDTHS[1:]), choices))
    destination('policy.cfg').write_text(cfg)
    save(destination('train.tsv'), scores)


def estimates(destination):
    med = {}
    for panel in ('test_a', 'test_b'):
        calls = base.read(destination(panel + '-cases.tsv.gz'))
        assert all(r['fallback'] == '0' for r in calls)
        med[panel] = base.medians(calls)
    result = []
    for name, panels in [('test_a', ('test_a',)), ('test_b', ('test_b',)), ('pooled', tuple(med))]:
        for width, shape in [('all', 'mix'), *((w, s) for w in base.WIDTHS for s in ('mix', *base.SHAPES))]:
            times = defaultdict(dict)
            cells = defaultdict(list)
            for panel in panels:
                for (w, s, arm, n), t in med[panel].items():
                    if width != 'all' and width != w or shape != 'mix' and shape != s:
                        continue
                    times[arm][n] = t
                    if arm == 'combined':
                        cells[panel, w, s].append(n)
            group = [sorted(v) for v in cells.values()]
            assert len(group) and all(len(v) == 8 for v in group)
            values = {m: statistics.mean(items.values()) for m, items in times.items()}
            rng = random.Random(1016923)
            samples = [[n for g in group for n in rng.choices(g, k=len(g))] for _ in range(2000)]
            for arm in (*ARMS, 'hybrid'):
                ratios = sorted(sum(times['combined'][n] for n in d) / sum(times[arm][n] for n in d)
                                for d in samples)
                result.append(dict(panel=name, bits=width, shape=shape, n=len(times[arm]), method=arm,
                                   mean_us=f'{values[arm]:.3f}', general_over_method=f'{values["combined"]/values[arm]:.6f}',
                                   lo95=f'{ratios[49]:.6f}', hi95=f'{ratios[1949]:.6f}'))
    save(destination('summary.tsv'), result)


def prepare_inputs(a, destination):
    archived = HERE / 'curve_cut-inputs.tsv'
    if archived.exists():
        # Replaying the archived labels avoids flagging their own manifest as a collision.
        rows = base.read(archived)
        import ctypes
        cert = ctypes.CDLL(str(a.libpari))
        cert.pari_init.argtypes = [ctypes.c_size_t, ctypes.c_ulong]
        cert.strtoi.argtypes = [ctypes.c_char_p]
        cert.strtoi.restype = ctypes.c_void_p
        cert.isprime.argtypes = [ctypes.c_void_p]
        cert.isprime.restype = ctypes.c_long
        cert.pari_init(16 << 20, 500000)
        try:
            for r in rows:
                w, idx = int(r['bits']), int(r['idx'])
                seed = SEEDS[r['panel']]
                assert seed == int(r['seed'])
                k = w // 2 if r['shape'] == 'balanced' else int(r['shape'][1:])
                rng = random.Random(f"shape-pair:{seed}:{w}:{r['shape']}:{idx}")
                while True:
                    p, q = sorted((base.draw_candidate_prime(k, rng), base.draw_candidate_prime(w-k, rng)))
                    if p < q and (p*q).bit_length() == w:
                        break
                assert (p, q, p*q) == tuple(int(r[f], 16) for f in ('p_hex', 'q_hex', 'n_hex'))
                assert all(cert.isprime(cert.strtoi(str(x).encode())) for x in (p, q))
        finally:
            cert.pari_close()
    else:
        with patch.object(base, 'SEEDS', SEEDS):
            rows = base.generate(a.libpari)
    ids = {r['n_hex'] for r in rows}
    assert len(ids) == len(rows) == 195
    assert not ids & {r['n_hex'] for r in base.read(HERE / 'hybrid_shape-inputs.tsv')}
    base.write(destination('inputs.tsv'), base.INPUT_FIELDS, rows)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('freeze', 'train', 'select', 'inputs', 'test_a', 'test_b', 'summary'))
    for key in ('build', 'grid', 'libpari', 'out'):
        cli.add_argument(key, type=lambda x: Path(x).resolve())
    a = cli.parse_args()
    dest = lambda tag: a.out / ('curve_cut-' + tag)
    built = json.loads((a.build / 'build.json').read_text())
    assert built['engine'] == digest(a.build / 'runner') and base.GRID_SHA == digest(a.grid)
    assert all(built['libs'][m] == digest(a.build / (m + '.dylib')) for m in ARMS)
    train = HERE / 'hybrid_shape-inputs.tsv'
    meta = dict(build=built, initial=digest(train), source=digest(Path(__file__)),
                harness=digest(Path(base.__file__)), seeds=SEEDS, arms=ARMS, eligible=CANDIDATES,
                widths=base.WIDTHS, four_shapes=base.SHAPES, train_rule='minimum complete per-input median mean per width across equally weighted shapes; ties by eligible order',
                primary='general time / selected complete time; require positive ratio over one on both fresh mixtures and pooled paired interval above one for confirmation',
                secondary='width, factor size, direct arms, stock, 2000 product-paired resamples stratified by width, shape and panel')
    if a.action == 'freeze':
        a.out.mkdir()
        dest('freeze.json').write_text(json.dumps(meta, indent=2) + '\n')
        return
    assert json.loads(dest('freeze.json').read_text()) == json.loads(json.dumps(meta))
    if a.action == 'select':
        select(dest)
        return
    if a.action == 'inputs':
        prepare_inputs(a, dest)
        dest('seal.json').write_text(json.dumps({
            'inputs': digest(dest('inputs.tsv')), 'policy': digest(dest('policy.cfg')),
            'training': digest(dest('train-cases.tsv.gz'))}, indent=2) + '\n')
        return
    if a.action == 'summary':
        estimates(dest)
        return
    if a.action == 'train':
        rows = base.read(train)
        with patch.object(base, 'ARMS', ARMS):
            base.measure('train', rows, a, dest)
    else:
        seal = json.loads(dest('seal.json').read_text())
        assert seal['inputs'] == digest(dest('inputs.tsv')) and seal['policy'] == digest(dest('policy.cfg'))
        assert seal['training'] == digest(dest('train-cases.tsv.gz'))
        rows = [dict(r, panel='holdout') if r['panel'] == a.action else r for r in base.read(dest('inputs.tsv'))]
        def target(tag):
            return dest(a.action + '-cases.tsv.gz') if tag == 'holdout-cases.tsv.gz' else dest(tag)
        with patch.object(base, 'ARMS', ARMS):
            base.measure('holdout', rows, a, target)
        measured = base.read(dest(a.action + '-cases.tsv.gz'))
        choices = [ARMS[int(line.split()[1])] for line in dest('policy.cfg').read_text().splitlines()]
        for row in measured:
            if row['method'] == 'hybrid':
                assert row['chosen'] == choices[base.WIDTHS.index(int(row['bits']))]
            row['panel'] = a.action
        base.write(dest(a.action + '-cases.tsv.gz'), base.TIME_FIELDS, measured)


if __name__ == '__main__':
    main()
