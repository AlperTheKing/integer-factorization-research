"""Reprice the fixed native setup and factor checks if every sieve fill were free."""
import csv
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean, median

root = Path(__file__).resolve().parent
with (root/'prefix_runs.tsv').open() as f:
    observations = list(csv.DictReader(f, delimiter='\t'))
with (root/'setup_budget.tsv').open('w') as f:
    out = csv.writer(f, delimiter='\t', lineterminator='\n')
    out.writerow(['bits','inputs','complete_us','setup_a4_us','optimistic_ratio','lo95','hi95',
                  'mean_target10_us','mean_budget_after_setup_a4_us'])
    for bits in (80,120):
        by_input=defaultdict(lambda: defaultdict(list))
        for row in observations:
            if int(row['bits'])==bits:
                if row['arm']=='prefix':
                    cost=int(row['setup_ns'])+int(row['a4_ns'])
                else:
                    assert row['arm']=='control'
                    cost=int(row['full_wall_ns'])
                by_input[row['n_hex']][row['arm']].append(cost/1000)
        assert len(by_input)==8
        pairs=[]
        for samples in by_input.values():
            assert len(samples['prefix'])==len(samples['control'])==16
            pairs.append((median(samples['control']),median(samples['prefix'])))
        rng=Random(104311+bits)
        ratios=[]
        for _ in range(4999):
            sample=rng.choices(pairs,k=len(pairs))
            ratios.append(sum(v[0] for v in sample)/sum(v[1] for v in sample))
        ratios.sort()
        control,retained=map(mean,zip(*pairs))
        out.writerow([bits,len(pairs),*(f'{x:.4f}' for x in (control,retained,control/retained,
                      ratios[124],ratios[4874],control/10,control/10-retained))])
