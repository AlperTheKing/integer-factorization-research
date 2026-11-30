"""Reanalyze the archived five ECM budgets. Writes the TSV to standard output."""
import csv
import gzip
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ('combined', 'budget30', 'budget45', 'budget67', 'unbalanced')
PANELS = ('train', 'confirm_a', 'confirm_b')
WIDTHS = (96, 112, 128)
SHAPES = ('p20', 'p26', 'p32', 'balanced')
IDENTITY = {
    'fixed': lambda key: (),
    'width': lambda key: key[1],
    'balance_hint': lambda key: (key[1], key[2] == 'balanced'),
    'shape_hint': lambda key: key[1:3],
    'individual': lambda key: key,
}


def load():
    with (HERE / 'shape_budget-levels.tsv').open() as stream:
        levels = list(csv.DictReader(stream, delimiter='\t'))
    curves = {}
    for width in WIDTHS:
        at_width = sorted((r for r in levels if int(r['bits']) == width),
                          key=lambda r: float(r['budget']))
        curves[width] = dict(zip(ARMS, (int(r['max_curves']) for r in at_width), strict=True))

    labels = {}
    for file in ('hybrid_shape-inputs.tsv', 'shape_budget-inputs.tsv'):
        with (HERE / file).open() as stream:
            for row in csv.DictReader(stream, delimiter='\t'):
                panel = row['panel']
                if panel not in PANELS:
                    continue
                width, shape = int(row['bits']), row['shape']
                n, p, q = (int(row[k], 16) for k in ('n_hex', 'p_hex', 'q_hex'))
                assert p < q and p*q == n and n.bit_length() == width
                assert p.bit_length() == (width//2 if shape == 'balanced' else int(shape[1:]))
                assert n not in labels
                labels[n] = (panel, width, shape, n)
    observed = defaultdict(lambda: defaultdict(dict))
    for panel in PANELS:
        with gzip.open(HERE / f'shape_budget-{panel}-cases.tsv.gz', 'rt') as stream:
            for row in csv.DictReader(stream, delimiter='\t'):
                arm = row['method']
                if arm not in ARMS:
                    continue
                key = labels[int(row['n_hex'], 16)]
                assert key[:3] == (panel, int(row['bits']), row['shape'])
                assert row['fallback'] == '0'
                rep = int(row['round'])
                reads = observed[key][arm]
                assert rep not in reads
                reads[rep] = int(row['wall_ns']) / 1000
    assert set(observed) == set(labels.values())
    cells = Counter(k[:3] for k in observed)
    assert len(cells) == len(PANELS)*len(WIDTHS)*len(SHAPES) and set(cells.values()) == {8}
    for key, methods in observed.items():
        rounds = set(range(7 if key[0] == 'train' else 8))
        assert set(methods) == set(ARMS) and all(set(x) == rounds for x in methods.values())
    return curves, observed


def medians(observed, curves, menu, parity=None):
    result = {}
    for key, by_arm in observed.items():
        values = defaultdict(list)
        for arm, samples in by_arm.items():
            option = curves[key[1]][arm] if menu == 'schedules' else arm
            values[option].extend(v for r, v in samples.items() if parity is None or r % 2 == parity)
        result[key] = {a: statistics.median(v) for a, v in values.items()}
    return result


def fit(data, keys, feature):
    groups = defaultdict(list)
    for key in keys:
        groups[feature(key)].append(key)
    return {g: min(data[rows[0]], key=lambda a: sum(data[k][a] for k in rows))
            for g, rows in groups.items()}


def evaluate(data, keys, policy, feature):
    return statistics.mean(data[k][policy[feature(k)]] for k in keys)


def break_even():
    curves, observed = load()
    data = medians(observed, curves, 'schedules')
    train = [k for k in observed if k[0] == 'train']
    policy = fit(data, train, IDENTITY['balance_hint'])
    writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(('bits', 'short_curves', 'long_curves', 'gain_unbalanced_us',
                     'penalty_balanced_us', 'break_even_balanced_share'))
    for w in WIDTHS:
        short, long = policy[w, True], policy[w, False]
        tests = [k for k in data if k[0] != 'train' and k[1] == w]
        gain = statistics.mean(data[k][short] - data[k][long] for k in tests if k[2] != 'balanced')
        penalty = statistics.mean(data[k][long] - data[k][short] for k in tests if k[2] == 'balanced')
        assert gain > 0 and penalty > 0
        writer.writerow((w, short, long, f'{gain:.3f}', f'{penalty:.3f}', f'{gain/(gain+penalty):.6f}'))


def analyze():
    curves, observed = load()
    train = [k for k in observed if k[0] == 'train']
    writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(('panels', 'menu', 'information', 'choice_fitted_on', 'n',
                     'default_us', 'choice_us', 'default_over_choice'))
    for menu in ('budgets', 'schedules'):
        data = medians(observed, curves, menu)
        split = [medians(observed, curves, menu, h) for h in (0, 1)]
        default = {w: (curves[w]['combined'] if menu == 'schedules' else 'combined') for w in WIDTHS}
        for panel in (*PANELS, 'A+B'):
            keys = [k for k in observed if k[0] == panel or (panel == 'A+B' and k[0] != 'train')]
            base = evaluate(data, keys, default, IDENTITY['width'])

            def record(info, source, original, score):
                writer.writerow((panel, menu, info, source, len(keys), f'{original:.3f}',
                                 f'{score:.3f}', f'{original / score:.6f}'))

            for info, feature in IDENTITY.items():
                if menu == 'schedules' and info == 'fixed':
                    continue  # Curve counts embody width-specific schedules.
                for source, learn in [('own_panel', keys), ('development', train)]:
                    if source == 'development' and (info == 'individual' or panel == 'train'):
                        continue
                    policy = fit(data, learn, feature)
                    record(info, source, base, evaluate(data, keys, policy, feature))
            if panel == 'train':
                continue
            # An input identifier is known across timing repeats only for this diagnostic.
            across = [evaluate(split[1-h], keys, fit(split[h], keys, IDENTITY['individual']),
                               IDENTITY['individual']) for h in (0, 1)]
            split_base = statistics.mean(evaluate(part, keys, default, IDENTITY['width']) for part in split)
            record('individual', 'opposite_round_parity', split_base, statistics.mean(across))


if __name__ == '__main__':
    if sys.argv[1:] == ['--mixture']:
        break_even()
    elif not sys.argv[1:]:
        analyze()
    else:
        raise SystemExit('usage: budget_ceiling.py [--mixture]')
