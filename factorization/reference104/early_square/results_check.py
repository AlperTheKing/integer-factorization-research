"""Verify archival inputs, row identities, nested clocks, paired ratios and frozen source files."""
import csv
import gzip
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def rows(path):
    with (gzip.open(path, 'rt') if path.suffix == '.gz' else path.open()) as file:
        return list(csv.DictReader(file, delimiter='\t'))


def main():
    case = {r['n_hex']:r for r in rows(HERE/'inputs.tsv') if r['group']=='balanced'}
    calls, blocks, ratios = [rows(HERE/name) for name in ('calls.tsv.gz','blocks.tsv','ratios.tsv')]
    assert len(case)==18 and len(calls)==648 and len(blocks)==108
    pins = json.loads((HERE/'pins.json').read_text())
    for name, digest in pins.items():
        if '/' not in name and (HERE/name).is_file():
            assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==digest, name
    by_key=defaultdict(list)
    statuses=Counter()
    for row in calls:
        label=case[row['n_hex']]
        assert all(label[k]==row[k] for k in ('p_hex','q_hex','bits','seed'))
        n,p,q=(int(row[k],16) for k in ('n_hex','p_hex','q_hex'))
        assert n.bit_length()==int(row['bits']) and n==p*q and 1<p<q<n
        assert int(row['wall_ns'])>=int(row['factor_ns'])+int(row['a4_ns'])>0
        statuses.update((row['p_status'],row['q_status']))
        by_key[row['n_hex'],row['arm'],row['workers']].append((int(row['repeat']),int(row['wall_ns'])))
    assert len(by_key)==216 and statuses=={'2':1296}
    assert all(sorted(i for i,t in group)==[0,1,2] for group in by_key.values())
    assert all(r['status']=='0' and r['requested']==r['returned']=='7' for r in blocks)
    times={keys:median(t for i,t in group) for keys,group in by_key.items()}
    for r in ratios:
        include=[n for n,g in case.items() if r['bits'] in ('all',g['bits'])]
        def total(arm):return sum(times[n,arm,r['workers']] for n in include)
        assert round(total(r['reference'])/total(r['candidate']),6)==float(r['ratio'])
    print('Verified all 648 factor pairs, 1296 A4 calls, 108 blocks, paired time ratios and archived sources.')

if __name__=='__main__':main()
