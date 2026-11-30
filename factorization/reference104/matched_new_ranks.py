"""Compute exact-width rankings and per-input wins from the archived paired runs."""
import csv
import gzip
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def ranking(raw, policy):
    observations = defaultdict(list)
    with gzip.open(raw, 'rt') as source:
        for r in csv.DictReader(source, delimiter='\t'):
            observations[r['engine'], int(r['bits']), r['seed'], r['id']].append(int(r['wall_ns']))
    medians = {k:statistics.median(v)/1000 for k,v in observations.items()}
    methods = sorted({k[0] for k in medians})
    for bits in range(72,105):
        cases = [(s,i) for m,b,s,i in medians if m == 'combined' and b == bits]
        assert len(cases) == 4
        by_method = {m:[medians[m,bits,*k] for k in cases] for m in methods}
        avgs = {m:statistics.mean(group) for m,group in by_method.items()}
        fastest = Counter()
        for i in range(len(cases)):
            minimum = min(obs[i] for obs in by_method.values())
            for m in methods:
                fastest[m] += by_method[m][i] == minimum
        order = sorted(avgs,key=avgs.get)
        win_counts = ','.join(f'{m}={fastest[m]}' for m in order if fastest[m])
        yield (policy, bits, ','.join(order), win_counts,
               *(f'{avgs.get(m,0):.3f}' if m in avgs else '-'
                 for m in ('combined','stock','mainline','embedded','ruler')),
               f'{avgs["stock"]/avgs["combined"]:.5f}', f'{avgs["mainline"]/avgs["combined"]:.5f}')


if __name__ == '__main__':
    with (HERE/'matched_new-ranks.tsv').open('w') as out:
        writer = csv.writer(out,delimiter='\t',lineterminator='\n')
        writer.writerow('policy bits fastest_to_slowest individual_wins combined_us stock_us mainline_us embedded_us ruler_us stock_div_combined mainline_div_combined'.split())
        writer.writerows(ranking(HERE/'matched_new-cases.tsv.gz', 'trained_grid'))
        writer.writerows(ranking(HERE/'matched_new-defaults-cases.tsv.gz', 'all_defaults'))
