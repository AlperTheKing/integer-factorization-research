"""Frozen stress panels for the existing TIFA stream selector."""
import argparse
from collections import defaultdict
import csv
import itertools
import json
from pathlib import Path
import random

import history_switch_study as base

WIDTHS = base.WIDTHS
REGIMES = ('iid75', 'iid90', 'cluster75')
STREAMS = 6
LENGTH = 48
REPEATS = 3
PERMUTATIONS = tuple(itertools.permutations(base.ARMS))


def seed_for(width, regime, stream):
    return 871019 + 97 * (stream + STREAMS * (REGIMES.index(regime) + len(REGIMES) * WIDTHS.index(width)))


def shapes(width, regime, seed):
    state = random.Random(f'history-stress-state:{seed}')
    other = random.Random(f'history-stress-unbalanced:{seed}')
    balanced = False
    for idx in range(LENGTH):
        if regime == 'cluster75':
            threshold = (19 if balanced else 3) if idx else 15
        else:
            threshold = 15 if regime == 'iid75' else 18
        balanced = state.randrange(20) < threshold
        yield width // 2 if balanced else other.choice((20, 26, 32))


def make_panel(pari):
    def draw(bits, rng, cert):
        while True:
            v = (1 << (bits - 1)) | rng.getrandbits(bits - 1) | 1
            if cert.prime(v):
                return v

    rows = []
    for w, regime, stream in itertools.product(WIDTHS, REGIMES, range(STREAMS)):
        seed = seed_for(w, regime, stream)
        cert = base.Cert(pari)
        try:
            for idx, small in enumerate(shapes(w, regime, seed)):
                rng = random.Random(f'history-stress-primes:{seed}:{idx}')
                while True:
                    p, q = sorted((draw(small, rng, cert), draw(w - small, rng, cert)))
                    n = p * q
                    if p < q and n.bit_length() == w:
                        break
                rows.append(dict(bits=w, regime=regime, stream=stream, seed=seed, idx=idx,
                                 n_hex=f'{n:x}', p_hex=f'{p:x}', q_hex=f'{q:x}'))
        finally:
            cert.close()
    ns = {r['n_hex'] for r in rows}
    assert len(ns) == len(rows) == len(WIDTHS)*len(REGIMES)*STREAMS*LENGTH
    for path in base.HERE.parent.glob('**/*inputs*.tsv'):
        if path.name == 'history_stress-inputs.tsv':
            continue
        with path.open() as f:
            other = csv.DictReader((row for row in f if not row.startswith('#')), delimiter='\t')
            if other.fieldnames and 'n_hex' in other.fieldnames:
                assert not any(r['n_hex'].lower().removeprefix('0x') in ns for r in other), path
    return rows


def measure(args, rows):
    groups = defaultdict(list)
    for row in rows:
        groups[int(row['bits']), row['regime'], int(row['stream'])].append(row)
    calls = []
    for rep in range(REPEATS):
        keys = sorted(groups)
        random.Random(871813 + rep).shuffle(keys)
        for key in keys:
            stream = key[-1]
            initial = PERMUTATIONS[stream]
            sequence = initial[rep:] + initial[:rep]
            for slot, arm in enumerate(sequence):
                panel = groups[key]
                for row in base.verify(arm, panel, base.solve(args, arm, panel)):
                    calls.append(dict(rep=rep, slot=slot, arm=arm, **row))
    assert len(calls) == REPEATS*len(base.ARMS)*len(rows) and all(r['fallback'] == 0 for r in calls)
    base.write(args.out/'history_stress-calls.tsv.gz', calls)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('phase', choices=('freeze', 'measure'))
    for arg in ('build', 'grid', 'pari', 'out'):
        cli.add_argument(arg, type=lambda x: Path(x).resolve())
    args = cli.parse_args()
    original = json.loads((base.HERE/'history_switch-freeze.json').read_text())
    assert original['study'] == base.bench.sha(Path(base.__file__))
    assert base.bench.sha(args.grid) == original['grid']
    native = json.loads((args.build/'build.json').read_text())
    for name, digest in native.items():
        path = base.HERE/name if name.endswith(('.py', '.rs')) else args.build/name
        assert base.bench.sha(path) == digest
    assert json.loads(json.dumps(base.LIMITS)) == original['thresholds']
    for source in ('history_switch.rs', 'history_switch_build.py', 'driver.c', 'general.dylib', 'sieve.dylib', 'arms.cfg'):
        assert native[source] == original['build'][source]
    assert not list((args.build/'empty').iterdir())
    manifest = args.out/'history_stress-inputs.tsv'
    pin = args.out/'history_stress-freeze.json'
    if args.phase == 'freeze':
        args.out.mkdir()
        base.write(manifest, make_panel(args.pari))
    config = dict(widths=WIDTHS, regimes=REGIMES, length=LENGTH, streams_per_cell=STREAMS,
                  reps=REPEATS, seeds=[seed_for(w,g,i) for w in WIDTHS for g in REGIMES for i in range(STREAMS)],
                  Markov='stationary start 3/4, next B with probability 19/20 given B or 3/20 given U',
                  nonbalanced='small width uniform 20/26/32, independent RNG. No exact quotas.',
                  order='three cyclic rotations, one initial permutation per stream and all six per cell',
                  primary='each regime: mean of per-input median times vs both fixed arms; compute min of fixed means per regime; pair whole-stream bootstrap stratified by width, 4000 draws',
                  thresholds=base.LIMITS, native=native, study=base.bench.sha(Path(__file__)),
                  analysis=base.bench.sha(Path(__file__).with_name('history_stress_summary.py')),
                  original=base.bench.sha(base.HERE/'history_switch-freeze.json'),
                  grid=base.bench.sha(args.grid), manifest=base.bench.sha(manifest))
    if args.phase == 'freeze':
        pin.write_text(json.dumps(config, indent=2)+'\n')
    else:
        assert json.loads(pin.read_text()) == json.loads(json.dumps(config))
        measure(args, base.table(manifest))


if __name__ == '__main__':
    main()
