"""Generate the frozen Rust public panel and certify each factor using PARI."""
import argparse
import csv
import ctypes
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'adic104'))
from bench_inputs import generate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pari', type=Path)
    parser.add_argument('--replication', action='store_true', help='generate the separate post-freeze public panel')
    args = parser.parse_args()
    lib = ctypes.CDLL(str(args.pari))
    lib.pari_init.argtypes = [ctypes.c_size_t, ctypes.c_ulong]
    lib.strtoi.argtypes = [ctypes.c_char_p]
    lib.strtoi.restype = ctypes.c_void_p
    lib.isprime.argtypes = [ctypes.c_void_p]
    lib.isprime.restype = ctypes.c_long
    lib.pari_init(16_000_000, 100_000)
    rows = generate((106003, 106019) if args.replication else (105911, 105923))
    numbers = {n for _, _, _, n, _, _ in rows}
    assert len(numbers) == 132
    prior = list((HERE.parent / 'results').glob('*inputs*.tsv'))
    prior.extend(HERE.parent.glob('*/service_inputs.tsv'))
    if args.replication:
        prior.append(HERE / 'inputs.tsv')
    for manifest in prior:
        with manifest.open() as file:
            old = csv.DictReader((line for line in file if not line.startswith('#')), delimiter='\t')
            if old.fieldnames and 'n_hex' in old.fieldnames:
                assert not any(int(r['n_hex'], 16) in numbers for r in old), manifest
    print('seed', 'id', 'bits', 'n_hex', 'p_hex', 'q_hex', sep='\t')
    for seed, i, bits, n, p, q in rows:
        assert p * q == n and n.bit_length() == bits
        assert all(lib.isprime(lib.strtoi(str(x).encode())) == 1 for x in (p, q))
        print(seed, i, bits, f'{n:x}', f'{p:x}', f'{q:x}', sep='\t')
    lib.pari_close()


if __name__ == '__main__':
    main()
