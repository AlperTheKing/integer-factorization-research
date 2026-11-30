"""Summarize matched stock vs packed-root TIFA 0.5.2 calls across five experiments."""
import csv
import gzip
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
STUDIES = (
    ('root_product', '', 'root_product-default-cases.tsv.gz', 'stock052', 'root_power8', 10),
    ('root_product', '', 'root_product-cases.tsv.gz', 'stock052', 'root_power8', 10),
    ('shared_scale', 'ab', 'shared_scale-cases.tsv.gz', 'stock', 'combined', 6),
    ('dependency_order', 'ab', 'dependency_order-cases.tsv.gz', 'stock', 'combined', 6),
    ('packed_extract', 'ab', 'packed_extract-cases.tsv.gz', 'stock', 'combined', 8),
    ('packed_numerator-c', '', 'packed_numerator-c-cases.tsv.gz', 'stock', 'base', 6),
)


def collect():
    all_panels = defaultdict(dict)
    for study, panels, filename, stock, combined, repeats in STUDIES:
        labels = {}
        for panel in list(panels) or ['']:
            name = f'{study}-{panel}' if panel else study
            with (HERE / f'{name}-inputs.tsv').open() as stream:
                for row in csv.DictReader(stream, delimiter='\t'):
                    key = (panel, row['seed'], row['id'])
                    n = int(row['n_hex'], 16)
                    assert key not in labels and n.bit_length() == int(row['bits'])
                    labels[key] = n
        times = defaultdict(lambda: defaultdict(list))
        with gzip.open(HERE / filename, 'rt') as stream:
            for row in csv.DictReader(stream, delimiter='\t'):
                if row['arm'] not in (stock, combined):
                    continue
                assert row['fallback'] == '0'
                panel = row.get('panel', '')
                n = labels[panel, row['seed'], row['id']]
                assert n.bit_length() == int(row['bits'])
                times[panel, row.get('policy') or row['hint'], n][row['arm']].append(int(row['wall_ns']))
        for (panel, policy, n), arms in times.items():
            assert all(len(arms[a]) == repeats for a in (stock, combined))
            name = f'{study}-{panel}' if panel else study
            cases = all_panels[policy, name]
            assert n not in cases
            cases[n] = tuple(median(arms[a]) / 1000 for a in (stock, combined))
    return all_panels


def record(writer, policy, name, cases):
    stock = mean(a for a, _ in cases.values())
    combined = mean(b for _, b in cases.values())
    wins = sum(b < a for a, b in cases.values())
    writer.writerow([policy, name, len(cases), f'{stock:.3f}', f'{combined:.3f}',
                     f'{stock / combined:.5f}', wins])


def main():
    panels = collect()
    general_inputs = set().union(*(cases.keys() for (hint, _), cases in panels.items() if hint == 'default'))
    for (hint, name), cases in panels.items():
        if hint == 'balanced' and name == 'packed_numerator-c':
            assert cases.keys().isdisjoint(general_inputs)
        elif hint == 'balanced':
            assert cases.keys() == panels['default', name].keys()
    writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(['input_hint', 'panel', 'inputs', 'stock_us', 'combined_us',
                     'stock_over_combined', 'combined_wins'])
    for policy, expected in [('default', 7), ('balanced', 6)]:
        selected = [(name, cases) for (hint, name), cases in panels.items() if hint == policy]
        assert len(selected) == expected
        pooled = {}
        for name, cases in selected:
            assert len(cases) == 132 and not (pooled.keys() & cases.keys())
            assert all(sum(n.bit_length() == bits for n in cases) == 4 for bits in range(72, 105))
            record(writer, policy, name, cases)
            pooled.update(cases)
        record(writer, policy, 'all', pooled)


if __name__ == '__main__':
    main()
