"""Audit the dyadic family on certified inputs without using a time as an outcome."""
import argparse
import csv
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('panel', 'runner', 'audit_build', 'a4', 'grid', 'empty', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with args.panel.open() as stream:
        rows = [r for r in csv.DictReader(stream, delimiter='\t') if r['panel'] == 'train']
    # The first training case in every shape/width cell is fixed here.
    cases = {}
    for row in rows:
        cases.setdefault((row['bits'], row['shape']), row)
    assert len(cases) == 12
    with args.output.open('w') as stream:
        out = csv.writer(stream, delimiter='\t', lineterminator='\n')
        out.writerow('bits shape n_hex threads e p_hex q_hex checked_polys checked_odd_roots'.split())
        for row in cases.values():
            n = int(row['n_hex'], 16)
            for cap in (1, 2):
                for e in (2, 3, 4):
                    environment = dict(os.environ, DYADIC_TRACE='1',
                                       PAIRPROOF_REFERENCES=str((args.audit_build/f'e{e}').resolve()),
                                       A4PAIR_LIB=str(args.a4.resolve()), OMP_NUM_THREADS='1',
                                       TIFA_TUNING_DIR=str((args.grid if int(row['bits'])<=104 else args.empty).resolve()))
                    run = subprocess.run([args.runner.resolve(),f'retained{cap}'], env=environment,
                                         input=row['n_hex']+'\n', text=True,capture_output=True,
                                         check=True,timeout=25)
                    mode, hn, p, q, wall, cpu, engine, fallback = run.stdout.split()
                    assert set((p,q)) == set((row['p_hex'],row['q_hex'])) and hn == row['n_hex']
                    assert mode == engine == f'retained{cap}' and fallback == '0'
                    count = roots = 0
                    for line in run.stderr.splitlines():
                        tag, disc, power, a, b, count_roots = line.split()
                        d, a, b = int(disc,16), int(a,16), int(b,16)
                        assert tag=='D' and int(power)==e and d % n == 0
                        assert a % 2 and b % 4 == 1 and (b*b-d) % ((2<<e)*a) == 0
                        assert int(count_roots)>0
                        count += 1
                        roots += int(count_roots)
                    out.writerow([row['bits'],row['shape'],hn,cap,e,p,q,count,roots])


if __name__ == '__main__':
    main()
