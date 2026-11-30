"""Compare signed KS score bits, residues, and complete split paths against m3."""
import argparse
import collections
import csv
import ctypes
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess

HERE = Path(__file__).resolve().parent
UINT = ctypes.c_uint32
SIZES = [1, 3, 4, 5, 14, 64, 100, 148, 149, 150, 400]


def rows(path):
    with path.open() as source:
        return list(csv.DictReader(source, delimiter='\t'))


class Check:
    def __init__(self, root):
        self.positive = ctypes.CDLL(str(root / 'm0' / 'retained.dylib'))
        self.control = ctypes.CDLL(str(root / 'm3' / 'retained.dylib'))
        self.fused = ctypes.CDLL(str(root / 'm4' / 'retained.dylib'))
        for lib in (self.fused, self.control, self.positive):
            lib.signed_native_choice.argtypes = [ctypes.c_char_p]
            lib.signed_native_choice.restype = ctypes.c_int
        self.fused.fused_check.argtypes = [ctypes.c_char_p, UINT, ctypes.POINTER(UINT)]
        self.fused.fused_check.restype = ctypes.c_int

    def check(self, nhex, size=0, expected=None):
        hn = nhex.encode()
        values = (UINT * 8)()
        k = self.fused.fused_check(hn, size, values)
        if not k:
            raise AssertionError((nhex, size, list(values)))
        if not size:
            assert k == self.control.signed_native_choice(hn) == self.fused.signed_native_choice(hn)
        if expected is not None:
            assert k == int(expected)
        return k, list(values)

    def check_positive_passthrough(self, nhex):
        hn = nhex.encode()
        k = self.control.signed_native_choice(hn)
        assert k > 0 and k == self.fused.signed_native_choice(hn) == self.positive.signed_native_choice(hn)


def trace(args, row, provider):
    env = dict(os.environ, PAIRPROOF_REFERENCES=str(provider),
               SIGNED_NATIVE_TRACE='1', OMP_NUM_THREADS='1',
               A4PAIR_LIB=str(args.a4), TIFA_TUNING_DIR=str(args.grid))
    result = subprocess.run([args.runner, 'retained1'], input=row['n_hex']+'\n',
                            text=True, capture_output=True, env=env, check=True, timeout=35)
    arm, output, p, q, wall, cpu, engine, hit = result.stdout.split()
    assert (arm, output, p, q, engine, hit) == (
        'retained1', row['n_hex'], row['p_hex'], row['q_hex'], 'retained1', '0')
    assert int(p, 16)*int(q, 16) == int(output, 16)
    lines = result.stderr.splitlines()
    for line in lines:
        tag, disc, a, b, roots = line.split()
        disc, a, b = [int(x, 16) for x in (disc, a, b)]
        assert tag == 'P' and disc == int(row['signed_k'])*int(output, 16)
        assert (b*b-disc) % a == 0 and int(roots) > 0
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('qa', 'grid', 'runner', 'a4', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    os.environ['TIFA_TUNING_DIR'] = str(args.grid.resolve())
    libraries = {name: Check(args.qa/name) for name in ('general', 'balanced')}
    summaries = []
    cases = collections.Counter()
    for name in ('inputs.tsv', 'signed_inputs.tsv', 'replication/signed_inputs.tsv'):
        path = HERE/name
        inputs = rows(path)
        summaries.append(dict(file=name, source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                              inputs=len(inputs)))
        for row in inputs:
            for policy, lib in libraries.items():
                k, v = lib.check(row['n_hex'], expected=row.get('signed_k'))
                cases[name, policy, int(row['bits']), *v[:2], *v[4:8], k < 0] += 1
    rng = random.Random(986337)
    lib = libraries['general']
    stress = collections.Counter()
    for bits in (72, 79, 96, 99, 100, 101, 104, 119, 128):
        for _ in range(12):
            x = rng.getrandbits(bits) | (1 << (bits-1)) | 1
            numbers = {'odd': x,
                       'divisible_by_15': x-(x-15) % 30,
                       'square_times_k': (rng.getrandbits((bits-3)//2) | (1 << ((bits-3)//2-1)) | 1)**2
                                         * rng.choice((3, 5, 7, 11, 13))}
            for category, n in numbers.items():
                for size in SIZES:
                    _, values = lib.check(f'{n:x}', size)
                    stress[category, values[6], values[7]] += 1
    passthrough = 0
    for bits in (32, 64, 70, 71, 129, 130, 255):
        for _ in range(8):
            n = rng.getrandbits(bits) | (1 << (bits-1)) | 1
            for other in libraries.values():
                other.check_positive_passthrough(f'{n:x}')
                passthrough += 1

    # Fixed cases exercise overlapping shortlist intervals on each side.
    targeted = []
    for nhex, expected in [('361f44c3651b9f805f1fdaa42c77', (2, 1)),
                           ('2ca994dd6394bd96225429fc409b', (1, 2))]:
        k, values = lib.check(nhex, 150)
        assert tuple(values[6:]) == expected
        targeted.append(dict(shape='near_tie', n_hex=nhex, k=k, counters=values))
    for divisor in (3, 5, 7):
        n = divisor*((1 << 40)+7)**2
        k, values = lib.check(f'{n:x}', 150)
        # Below 100 bits, k=1 was not eligible because n mod 8 != 1.
        # Its appearance proves that the positive square guard was exercised.
        assert n % 8 != 1 and values[2] == 1
        targeted.append(dict(shape='positive_square_guard', n_hex=f'{n:x}', k=k, counters=values))

    sample = rows(HERE/'replication/signed_inputs.tsv')
    trace_cases = []
    for negative in (False, True):
        row = next(r for r in sample if int(r['bits']) == 80 and (int(r['signed_k']) < 0) == negative)
        for policy in libraries:
            source = args.qa/policy
            control = trace(args, row, source/'m3')
            fused = trace(args, row, source/'m4')
            assert control == fused
            if policy == 'balanced':
                assert fused
            trace_cases.append(dict(n_hex=row['n_hex'], policy=policy, k=int(row['signed_k']),
                                    checked_polynomials=len(fused),
                                    checked_roots=sum(int(line.split()[-1]) for line in fused),
                                    trace_sha256=hashlib.sha256('\n'.join(fused).encode()).hexdigest()))
    result = dict(panels=summaries, outside_window=passthrough, trace_cases=trace_cases, targeted=targeted,
                  size_stress={'size_base': SIZES, 'columns': ['shape', 'finalists_pos', 'finalists_neg', 'checks'],
                               'rows': [list(k)+[v] for k, v in sorted(stress.items())]},
                  counts={'columns': ['panel', 'policy', 'bits', 'factor_base_size', 'primes_with_2',
                                      'candidates_pos', 'candidates_neg', 'finalists_pos',
                                      'finalists_neg', 'chose_negative', 'checks'],
                          'rows': [list(k)+[v] for k, v in sorted(cases.items())]})
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    print('panel checks', sum(cases.values()), 'explicit-size checks', sum(stress.values()),
          'outside-window controls', passthrough, 'matched traces', len(trace_cases))


if __name__ == '__main__':
    main()
