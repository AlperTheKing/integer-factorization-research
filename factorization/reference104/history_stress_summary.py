"""Stream-paired analysis of the three prespecified stress sources."""
from collections import Counter, defaultdict
import csv
import gzip
from pathlib import Path
import random
import statistics
import sys

import history_stress as study


def summarize(folder):
    labels = study.base.table(folder/'history_stress-inputs.tsv')
    by_n = {r['n_hex']: r for r in labels}
    streams = defaultdict(list)
    for r in labels:
        streams[int(r['bits']), r['regime'], int(r['stream'])].append(r)
    expected = {}
    for (w, regime, j), stream in streams.items():
        assert len(stream) == study.LENGTH
        history = []
        sizes = list(study.shapes(w, regime, study.seed_for(w, regime, j)))
        for idx, r in enumerate(stream):
            assert int(r['idx']) == idx
            p, q = int(r['p_hex'], 16), int(r['q_hex'], 16)
            assert p < q and p*q == int(r['n_hex'], 16) and p.bit_length() == sizes[idx]
            use = sum(history[-16:]) >= study.base.LIMITS[w]
            balanced = p.bit_length() == q.bit_length()
            expected[r['n_hex']] = (('sieve' if use else 'general'), balanced)
            history.append(balanced)
    times = defaultdict(dict)
    with gzip.open(folder/'history_stress-calls.tsv.gz', 'rt') as stream:
        for r in csv.DictReader(stream, delimiter='\t'):
            n, rep, arm = r['n_hex'], int(r['rep']), r['arm']
            label = by_n[n]
            assert (r['p_hex'], r['q_hex']) == (label['p_hex'], label['q_hex'])
            assert r['route'] == (expected[n][0] if arm == 'hybrid' else arm) and r['fallback'] == '0'
            permutation = study.PERMUTATIONS[int(label['stream'])]
            assert arm == permutation[(int(r['slot']) + rep) % len(permutation)]
            assert rep not in times[n, arm] and int(r['wall_ns']) > 0
            times[n, arm][rep] = int(r['wall_ns'])
    assert len(times) == len(labels)*len(study.base.ARMS)
    assert all(set(reps) == set(range(study.REPEATS)) for reps in times.values())

    arms = study.base.ARMS
    observations = {}
    for key, stream in streams.items():
        costs = [sum(statistics.median(times[r['n_hex'], arm].values()) for r in stream)/1000
                 for arm in arms]
        counts = Counter(expected[r['n_hex']] for r in stream)
        observations[key] = (costs, counts)
    rows = []
    for regime in study.REGIMES:
        for which in (*study.WIDTHS, 'all'):
            widths = study.WIDTHS if which == 'all' else (which,)
            cells = [[observations[w, regime, j] for j in range(study.STREAMS)] for w in widths]
            flat = sum(cells, [])
            n = len(flat)*study.LENGTH
            means = [sum(x[0][i] for x in flat)/n for i in range(3)]
            counts = sum((x[1] for x in flat), Counter())
            rng = random.Random(871831)
            bounds = [[], [], []]
            for _ in range(4000):
                sample = [obs for cell in cells for obs in rng.choices(cell, k=len(cell))]
                g, s, h = (sum(x[0][i] for x in sample) for i in range(3))
                for boot, num in zip(bounds, (g, s, min(g, s))):
                    boot.append(num/h)
            bases = (*means[:2], min(means[:2]))
            row = dict(regime=regime, bits=which, streams=len(flat), inputs=n,
                       balanced=counts['sieve',True]+counts['general',True],
                       sieve_on_bal=counts['sieve',True], sieve_on_unbal=counts['sieve',False],
                       general_us=round(means[0],3), sieve_us=round(means[1],3),
                       hybrid_us=round(means[2],3), best_fixed=arms[means.index(bases[2])])
            for name, val, samples in zip((*arms[:2], 'best'), bases, bounds):
                samples.sort()
                row[name+'_over_hybrid'] = round(val/means[2],6)
                row[name+'_lo95'] = round(samples[100],6)
                row[name+'_hi95'] = round(samples[3899],6)
            rows.append(row)
    study.base.write(folder/'history_stress-summary.tsv',rows)


if __name__ == '__main__':
    summarize(Path(sys.argv[1]))
