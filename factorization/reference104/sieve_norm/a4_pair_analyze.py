"""Paired input bootstrap of the separately timed, certified A4 comparison."""
from collections import defaultdict
import csv
import gzip
from pathlib import Path
import random
from statistics import mean, median

HERE=Path(__file__).resolve().parent
MODES=('prime_first','default','sqft3','mr64')
DRAWS=5000


def main():
    with gzip.open(HERE/'a4_pair_calls.tsv.gz','rt') as f: raw=list(csv.DictReader(f,delimiter='\t'))
    assert len(raw)==2240
    groups=defaultdict(list)
    for r in raw:
        assert r['p_status']==r['q_status']=='2' and int(r['p_hex'],16)*int(r['q_hex'],16)==int(r['n_hex'],16)
        groups[r['bits'],r['seed'],r['n_hex'],r['method']].append(int(r['pair_ns']))
    assert len(groups)==320 and all(len(v)==7 for v in groups.values())
    keys=sorted({(w,s,n) for w,s,n,m in groups})
    obs={key:[median(groups[*key,method]) for method in MODES] for key in keys}
    entries=[]
    for width in ('all','144','156','168','180','192'):
        strata=defaultdict(list)
        for (w,s,n),row in obs.items():
            if width in ('all',w):strata[w,s].append(row)
        assert {len(v) for v in strata.values()}=={8}
        cases=[v for g in strata.values() for v in g]
        results=[[] for _ in MODES]
        rng=random.Random('a4-pair-case-bootstrap/'+width)
        for _ in range(DRAWS):
            draw=[rng.choice(g) for g in strata.values() for _ in g]
            sums=[sum(v[i] for v in draw) for i in range(len(MODES))]
            for i in range(len(MODES)):results[i].append(sums[i]/sums[0])
        totals=[sum(v[i] for v in cases) for i in range(len(MODES))]
        for i,m in enumerate(MODES):
            sorted_ratios=sorted(results[i]); k=DRAWS//40
            entries.append(dict(bits=width,method=m,independent_pairs=len(cases),repetitions=7,
                       mean_case_median_ns=round(totals[i]/len(cases),3),ratio_to_prime_first=round(totals[i]/totals[0],6),
                       paired_lo=round(sorted_ratios[k-1],6),paired_hi=round(sorted_ratios[-k],6),bootstrap_draws=DRAWS))
    with (HERE/'a4_pair_intervals.tsv').open('w') as out:
        writer=csv.DictWriter(out,list(entries[0]),delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(entries)
    for raw in entries[:4]: print(raw['method'],raw['ratio_to_prime_first'],raw['paired_lo'],raw['paired_hi'])

if __name__=='__main__':main()
