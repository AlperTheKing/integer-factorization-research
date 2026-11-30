"""Compute the value of a free choice between two complete general factoring calls."""
import csv
import gzip
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINES = ('combined_general', 'yama_upstream')


def input_medians(panel):
    grouped = defaultdict(lambda: defaultdict(list))
    with gzip.open(HERE / f'{panel}-cases.tsv.gz', 'rt') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            if row['engine'] in ENGINES:
                assert row['fallback'] == '0'
                key = (int(row['bits']), row['seed'], row['id'])
                grouped[key][row['engine']].append(int(row['wall_ns']))
    assert len(grouped) == 132
    for (bits, _, _), times in grouped.items():
        assert all(len(times[engine]) == 8 for engine in ENGINES)
        tifa, yama = (statistics.median(times[engine]) / 1000 for engine in ENGINES)
        yield bits, tifa, yama


def main():
    writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(['panel', 'inputs', 'tifa_us', 'yama_us', 'free_choice_us',
                     'max_extra_speed', 'yama_wins', 'best_fixed_cutoff_bits', 'cutoff_us'])
    for panel in ('rustlib', 'rustlib-root'):
        samples = list(input_medians(panel))
        tifa_mean = statistics.mean(tifa for _, tifa, _ in samples)
        yama_mean = statistics.mean(yama for _, _, yama in samples)
        oracle_mean = statistics.mean(min(tifa, yama) for _, tifa, yama in samples)
        # 71 and 104 select a single implementation for the entire measured panel.
        cutoffs = {
            cutoff: statistics.mean(yama if bits <= cutoff else tifa for bits, tifa, yama in samples)
            for cutoff in range(71, 105)
        }
        best_cutoff = min(cutoffs, key=cutoffs.get)
        wins = sum(yama < tifa for _, tifa, yama in samples)
        writer.writerow([panel, len(samples), f'{tifa_mean:.3f}', f'{yama_mean:.3f}',
                         f'{oracle_mean:.3f}', f'{tifa_mean / oracle_mean:.6f}', wins,
                         best_cutoff, f'{cutoffs[best_cutoff]:.3f}'])


if __name__ == '__main__':
    main()
