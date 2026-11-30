"""Generate and certify disjoint training, confirmation and warm-up input panels."""
import argparse
import csv
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'cofactor_strategy'))
from study_setup import Cert, PARI, draw_candidate_prime

WIDTHS = (72, 80, 96, 104, 120, 128)
SEEDS = {'train': (1172003,1172017), 'holdout': (1172051,1172063), 'warm': (1172081,)}
COUNTS = {'train': 4, 'holdout': 6, 'warm': 1}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output', type=Path)
    ap.add_argument('--pari', type=Path, default=PARI)
    args = ap.parse_args()
    data = []
    used = set()
    cert = Cert(args.pari)
    try:
        for part, seeds in SEEDS.items():
            for seed in seeds:
                for bits in WIDTHS:
                    for shape in ('balanced', 'third'):
                        small = bits // (2 if shape == 'balanced' else 3)
                        for i in range(COUNTS[part]):
                            rng = random.Random(f'dyadic-family-01/{seed}/{bits}/{shape}/{i}')
                            while True:
                                p, q = sorted((draw_candidate_prime(small,rng), draw_candidate_prime(bits-small,rng)))
                                n = p*q
                                if n.bit_length()==bits and p!=q and n not in used and cert.prime(p) and cert.prime(q):
                                    break
                            used.add(n)
                            data.append((part,seed,bits,shape,i,f'{n:x}',f'{p:x}',f'{q:x}'))
    finally:
        cert.close()
    ids={row[5] for row in data}
    for manifest in ROOT.rglob('*inputs*.tsv'):
        if manifest.resolve() in {args.output.resolve(), (HERE/'inputs.tsv').resolve()}:
            continue
        with manifest.open() as f:
            reader=csv.DictReader((s for s in f if not s.startswith('#')),delimiter='\t')
            if reader.fieldnames and 'n_hex' in reader.fieldnames:
                assert all(r['n_hex'].lower().removeprefix('0x') not in ids for r in reader if r.get('n_hex')), manifest
    assert len(used)==len(data)==252
    with args.output.open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('panel seed bits shape id n_hex p_hex q_hex'.split())
        w.writerows(data)

if __name__=='__main__':
    main()
